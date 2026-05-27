from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol
from urllib.parse import urlparse

from factory_events import (
    EventContext,
    EventEnvelope,
    EventMetadata,
    EventSource,
    ProcessMeasurementPayload,
    ProtocolConnectionProfile,
    validate_connection_profile,
)

from factory_ingestion.ingest import EventStore

SENSITIVE_URL_CREDENTIAL_PATTERN = re.compile(r"(://)([^/@:]+):([^/@]+)@")


class MqttReadOnlyAdapterError(RuntimeError):
    """Base error for read-only MQTT adapter failures."""


class MqttConnectionProfilesStoreError(MqttReadOnlyAdapterError):
    """Raised when the configured connection profile store cannot be read."""


class MqttBrokerUnavailableError(MqttReadOnlyAdapterError):
    """Raised when the configured MQTT broker cannot be reached."""


class MqttMalformedPayloadError(MqttReadOnlyAdapterError):
    """Raised when a subscribed MQTT payload cannot be normalized."""


class MqttUnmappedTopicError(MqttReadOnlyAdapterError):
    """Raised when a message topic is outside the configured topic filters."""


@dataclass(frozen=True)
class MqttMessage:
    topic: str
    payload: bytes | str
    qos: int | None = None
    retained: bool = False


class MqttMessageSource(Protocol):
    async def read_configured_messages(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[MqttMessage]:
        """Read only messages from the topic filters configured on the MQTT profile."""


@dataclass(frozen=True)
class MqttEventContextDefaults:
    site_id: str = "unmapped_site"
    area_id: str = "unmapped_area"
    line_id: str = "unmapped_line"
    asset_id: str | None = None
    batch_id: str | None = None
    work_order_id: str | None = None
    unit: str = "unknown"
    simulated: bool = False


@dataclass(frozen=True)
class MqttAdapterRunResult:
    profiles_read: int
    messages_read: int
    emitted_events: int
    events_store_path: Path | None


class UnconfiguredMqttMessageSource:
    async def read_configured_messages(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[MqttMessage]:
        msg = (
            f"no MQTT broker message source is configured for profile {profile.id} "
            f"at {_redact_endpoint(profile.endpoint)}"
        )
        raise MqttBrokerUnavailableError(msg)


@dataclass(frozen=True)
class PahoMqttMessageSource:
    min_read_window_seconds: float = 0.2

    async def read_configured_messages(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[MqttMessage]:
        return await asyncio.to_thread(self._read_sync, profile)

    def _read_sync(self, profile: ProtocolConnectionProfile) -> list[MqttMessage]:
        if profile.mqtt is None:
            msg = f"MQTT profile {profile.id} is missing its mqtt config block."
            raise MqttBrokerUnavailableError(msg)

        try:
            import paho.mqtt.client as mqtt
        except ImportError as exc:
            msg = "paho-mqtt is required to read configured MQTT topic filters"
            raise MqttBrokerUnavailableError(msg) from exc

        endpoint = urlparse(profile.endpoint)
        if endpoint.scheme not in {"mqtt", "mqtts"} or endpoint.hostname is None:
            msg = f"unsupported MQTT endpoint for profile {profile.id}: {profile.endpoint}"
            raise MqttBrokerUnavailableError(msg)

        messages: list[MqttMessage] = []

        def on_message(_client, _userdata, message) -> None:
            messages.append(
                MqttMessage(
                    topic=str(message.topic),
                    payload=bytes(message.payload),
                    qos=int(message.qos),
                    retained=bool(message.retain),
                )
            )

        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=profile.mqtt.client_id,
        )
        client.on_message = on_message
        if endpoint.username is not None:
            client.username_pw_set(endpoint.username, endpoint.password)
        if profile.mqtt.use_tls or endpoint.scheme == "mqtts":
            client.tls_set()

        port = endpoint.port or (8883 if endpoint.scheme == "mqtts" else 1883)
        read_window_seconds = max(
            self.min_read_window_seconds,
            float(profile.acquisition.subscription_interval_seconds or 1.0),
        )

        connected = False
        loop_started = False
        try:
            client.connect(endpoint.hostname, port, keepalive=30)
            connected = True
            for topic_filter in profile.mqtt.topic_filters:
                client.subscribe(topic_filter, qos=profile.mqtt.qos)
            client.loop_start()
            loop_started = True
            time.sleep(read_window_seconds)
        except OSError as exc:
            msg = (
                f"unable to read MQTT broker {_redact_endpoint(profile.endpoint)} "
                f"for profile {profile.id}: {exc}"
            )
            raise MqttBrokerUnavailableError(msg) from exc
        finally:
            if loop_started:
                client.loop_stop()
            if connected:
                client.disconnect()

        return messages


def load_enabled_mqtt_profiles(profile_store_path: Path) -> list[ProtocolConnectionProfile]:
    if not profile_store_path.exists():
        return []

    try:
        raw_profiles = json.loads(profile_store_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        msg = f"connection profile store is not valid JSON: {profile_store_path}"
        raise MqttConnectionProfilesStoreError(msg) from exc

    if not isinstance(raw_profiles, list):
        msg = f"connection profile store must contain a list: {profile_store_path}"
        raise MqttConnectionProfilesStoreError(msg)

    profiles: list[ProtocolConnectionProfile] = []
    for raw_profile in raw_profiles:
        if not isinstance(raw_profile, dict):
            msg = "connection profile store entries must be JSON objects"
            raise MqttConnectionProfilesStoreError(msg)
        profile = validate_connection_profile(raw_profile)
        if profile.protocol == "mqtt" and profile.enabled:
            profiles.append(profile)
    return profiles


async def run_mqtt_read_only_adapter(
    *,
    profile_store_path: Path,
    events_store: EventStore,
    message_source: MqttMessageSource | None = None,
    context_defaults: MqttEventContextDefaults | None = None,
    poll_index: int = 0,
    timestamp: datetime | None = None,
) -> MqttAdapterRunResult:
    if poll_index < 0:
        msg = "poll_index must be greater than or equal to 0"
        raise ValueError(msg)

    profiles = load_enabled_mqtt_profiles(profile_store_path)
    source = message_source or PahoMqttMessageSource()
    defaults = context_defaults or MqttEventContextDefaults()
    event_timestamp = timestamp or datetime.now(UTC)
    messages_read = 0
    emitted_events = 0

    for profile in profiles:
        try:
            messages = await source.read_configured_messages(profile)
        except MqttReadOnlyAdapterError:
            raise
        except (ConnectionError, TimeoutError) as exc:
            msg = (
                f"unable to read MQTT broker {_redact_endpoint(profile.endpoint)} "
                f"for profile {profile.id}: {exc}"
            )
            raise MqttBrokerUnavailableError(msg) from exc

        messages_read += len(messages)
        for message in messages:
            _ensure_configured_topic(profile, message.topic)
            events = build_events_from_sparkplug_json(
                profile,
                message,
                poll_index=poll_index,
                timestamp=event_timestamp,
                context_defaults=defaults,
            )
            for event in events:
                events_store.append(event)
                emitted_events += 1

    return MqttAdapterRunResult(
        profiles_read=len(profiles),
        messages_read=messages_read,
        emitted_events=emitted_events,
        events_store_path=getattr(events_store, "path", None),
    )


def build_events_from_sparkplug_json(
    profile: ProtocolConnectionProfile,
    message: MqttMessage,
    *,
    poll_index: int,
    timestamp: datetime,
    context_defaults: MqttEventContextDefaults | None = None,
) -> list[EventEnvelope]:
    payload = _decode_payload(message)
    metrics = payload.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        msg = f"MQTT message on topic {message.topic} must contain a non-empty metrics list"
        raise MqttMalformedPayloadError(msg)

    defaults = context_defaults or MqttEventContextDefaults()
    events: list[EventEnvelope] = []
    for metric_index, raw_metric in enumerate(metrics):
        if not isinstance(raw_metric, dict):
            msg = f"MQTT metric at index {metric_index} on topic {message.topic} must be an object"
            raise MqttMalformedPayloadError(msg)
        events.append(
            _event_from_metric(
                profile,
                message,
                raw_metric,
                metric_index=metric_index,
                poll_index=poll_index,
                timestamp=timestamp,
                payload_context=payload.get("context"),
                defaults=defaults,
            )
        )
    return events


def topic_matches_filter(topic: str, topic_filter: str) -> bool:
    topic_levels = topic.split("/")
    filter_levels = topic_filter.split("/")

    for index, filter_level in enumerate(filter_levels):
        if filter_level == "#":
            return index == len(filter_levels) - 1
        if index >= len(topic_levels):
            return False
        if filter_level == "+":
            continue
        if filter_level != topic_levels[index]:
            return False
    return len(topic_levels) == len(filter_levels)


def _event_from_metric(
    profile: ProtocolConnectionProfile,
    message: MqttMessage,
    raw_metric: dict[str, Any],
    *,
    metric_index: int,
    poll_index: int,
    timestamp: datetime,
    payload_context: Any,
    defaults: MqttEventContextDefaults,
) -> EventEnvelope:
    metric_name = _required_string(raw_metric, "name", message.topic, metric_index)
    metric_value = _numeric_metric_value(raw_metric.get("value"), message.topic, metric_name)
    signal_id = _identifier_key(str(raw_metric.get("signal_id") or metric_name))
    metric_context = raw_metric.get("context")
    context = _context(defaults, payload_context, metric_context)
    event_id = (
        f"evt_mqtt_{_identifier_key(profile.id)}_{_identifier_key(message.topic)}_"
        f"{signal_id}_{poll_index:04d}_{metric_index:02d}"
    )
    return EventEnvelope(
        event_id=event_id,
        event_type="process.measurement.recorded",
        schema_version="1.0.0",
        timestamp=timestamp,
        source=EventSource(
            system=f"mqtt:{profile.id}",
            adapter="mqtt-read-only-adapter",
            source_event_id=(
                f"mqtt:{profile.id}:{message.topic}:{metric_name}:poll:{poll_index:04d}"
            ),
        ),
        context=context,
        payload=ProcessMeasurementPayload(
            signal_id=signal_id,
            signal_name=str(raw_metric.get("signal_name") or _signal_name(signal_id)),
            tag_name=f"{message.topic}:{metric_name}",
            value=metric_value,
            unit=str(raw_metric.get("unit") or defaults.unit),
            quality=_quality(raw_metric.get("quality")),
        ),
        metadata=EventMetadata(
            simulated=defaults.simulated,
            trace_id=f"trace_mqtt_{_identifier_key(profile.id)}_{poll_index:04d}",
        ),
    )


def _decode_payload(message: MqttMessage) -> dict[str, Any]:
    try:
        raw_payload = (
            message.payload.decode("utf-8")
            if isinstance(message.payload, bytes)
            else message.payload
        )
        decoded = json.loads(raw_payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        msg = f"malformed MQTT JSON payload on topic {message.topic}: {exc}"
        raise MqttMalformedPayloadError(msg) from exc

    if not isinstance(decoded, dict):
        msg = f"MQTT payload on topic {message.topic} must be a JSON object"
        raise MqttMalformedPayloadError(msg)
    return decoded


def _ensure_configured_topic(profile: ProtocolConnectionProfile, topic: str) -> None:
    if profile.mqtt is None:
        msg = f"MQTT profile {profile.id} is missing its mqtt config block."
        raise MqttUnmappedTopicError(msg)
    if any(
        topic_matches_filter(topic, topic_filter)
        for topic_filter in profile.mqtt.topic_filters
    ):
        return
    msg = (
        f"MQTT topic {topic} is not covered by configured topic filters "
        f"for profile {profile.id}"
    )
    raise MqttUnmappedTopicError(msg)


def _context(
    defaults: MqttEventContextDefaults,
    payload_context: Any,
    metric_context: Any,
) -> EventContext:
    context: dict[str, Any] = {}
    if isinstance(payload_context, dict):
        context.update(payload_context)
    if isinstance(metric_context, dict):
        context.update(metric_context)
    return EventContext(
        site_id=str(context.get("site_id") or defaults.site_id),
        area_id=str(context.get("area_id") or defaults.area_id),
        line_id=str(context.get("line_id") or defaults.line_id),
        asset_id=_optional_str(context.get("asset_id"), defaults.asset_id),
        batch_id=_optional_str(context.get("batch_id"), defaults.batch_id),
        work_order_id=_optional_str(context.get("work_order_id"), defaults.work_order_id),
    )


def _required_string(
    raw_metric: dict[str, Any],
    field_name: str,
    topic: str,
    metric_index: int,
) -> str:
    value = raw_metric.get(field_name)
    if not isinstance(value, str) or not value:
        msg = f"MQTT metric at index {metric_index} on topic {topic} must include {field_name}"
        raise MqttMalformedPayloadError(msg)
    return value


def _numeric_metric_value(value: Any, topic: str, metric_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        msg = (
            f"MQTT metric {metric_name} on topic {topic} returned a nonnumeric value "
            "that cannot be normalized as a process measurement"
        )
        raise MqttMalformedPayloadError(msg)
    return float(value)


def _quality(value: Any) -> Literal["good", "uncertain", "bad"]:
    if value is None:
        return "good"
    normalized = str(value).strip().lower()
    if normalized in ("good", "uncertain", "bad"):
        return normalized
    msg = f"MQTT metric quality must be one of good, uncertain, or bad: {value}"
    raise MqttMalformedPayloadError(msg)


def _optional_str(value: Any, fallback: str | None) -> str | None:
    if value is None:
        return fallback
    return str(value)


def _identifier_key(value: str) -> str:
    lowered = value.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", lowered).strip("_")
    return normalized or "unknown"


def _signal_name(signal_id: str) -> str:
    return " ".join(part.capitalize() for part in signal_id.split("_"))


def _redact_endpoint(endpoint: str) -> str:
    return SENSITIVE_URL_CREDENTIAL_PATTERN.sub(r"\1<redacted>@", endpoint)
