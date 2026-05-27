from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol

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


class OpcUaReadOnlyAdapterError(RuntimeError):
    """Base error for read-only OPC-UA adapter failures."""


class OpcUaConnectionProfilesStoreError(OpcUaReadOnlyAdapterError):
    """Raised when the configured connection profile store cannot be read."""


class OpcUaServerUnavailableError(OpcUaReadOnlyAdapterError):
    """Raised when an OPC-UA endpoint cannot be reached."""


class OpcUaConfiguredNodeReadError(OpcUaReadOnlyAdapterError):
    """Raised when a configured OPC-UA node cannot be read or normalized."""


@dataclass(frozen=True)
class OpcUaNodeValue:
    node_id: str
    value: float | int
    quality: Literal["good", "uncertain", "bad"] = "good"


class OpcUaNodeReader(Protocol):
    async def read_configured_nodes(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[OpcUaNodeValue]:
        """Read only the node IDs configured on the supplied OPC-UA profile."""


@dataclass(frozen=True)
class OpcUaEventContextDefaults:
    site_id: str = "unmapped_site"
    area_id: str = "unmapped_area"
    line_id: str = "unmapped_line"
    asset_id: str | None = None
    batch_id: str | None = None
    work_order_id: str | None = None
    unit: str = "unknown"
    simulated: bool = False


@dataclass(frozen=True)
class OpcUaAdapterRunResult:
    profiles_read: int
    nodes_read: int
    emitted_events: int
    events_store_path: Path | None


class AsyncuaOpcUaNodeReader:
    async def read_configured_nodes(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[OpcUaNodeValue]:
        if profile.opcua is None:
            msg = f"OPC-UA profile {profile.id} is missing its opcua config block."
            raise OpcUaConfiguredNodeReadError(msg)

        from asyncua import Client

        try:
            async with Client(profile.endpoint) as client:
                values: list[OpcUaNodeValue] = []
                for node_id in profile.opcua.node_ids:
                    try:
                        node = await _configured_node(client, profile, node_id)
                        value = await node.read_value()
                    except Exception as exc:
                        msg = (
                            f"failed to read configured OPC-UA node {node_id} "
                            f"for profile {profile.id}: {exc}"
                        )
                        raise OpcUaConfiguredNodeReadError(msg) from exc
                    values.append(_node_value(profile, node_id, value))
                return values
        except OpcUaConfiguredNodeReadError:
            raise
        except Exception as exc:
            msg = (
                f"unable to connect to OPC-UA endpoint {_redact_endpoint(profile.endpoint)} "
                f"for profile {profile.id}: {exc}"
            )
            raise OpcUaServerUnavailableError(msg) from exc


def load_enabled_opcua_profiles(profile_store_path: Path) -> list[ProtocolConnectionProfile]:
    if not profile_store_path.exists():
        return []

    try:
        raw_profiles = json.loads(profile_store_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        msg = f"connection profile store is not valid JSON: {profile_store_path}"
        raise OpcUaConnectionProfilesStoreError(msg) from exc

    if not isinstance(raw_profiles, list):
        msg = f"connection profile store must contain a list: {profile_store_path}"
        raise OpcUaConnectionProfilesStoreError(msg)

    profiles: list[ProtocolConnectionProfile] = []
    for raw_profile in raw_profiles:
        if not isinstance(raw_profile, dict):
            msg = "connection profile store entries must be JSON objects"
            raise OpcUaConnectionProfilesStoreError(msg)
        profile = validate_connection_profile(raw_profile)
        if profile.protocol == "opcua" and profile.enabled:
            profiles.append(profile)
    return profiles


async def _configured_node(client, profile: ProtocolConnectionProfile, node_id: str):
    if _looks_like_opcua_node_id(node_id):
        return client.get_node(node_id)

    if profile.opcua is None or not profile.opcua.namespace_uris:
        msg = (
            f"configured OPC-UA node {node_id} for profile {profile.id} is a browse path, "
            "but no namespace_uris were configured"
        )
        raise OpcUaConfiguredNodeReadError(msg)

    namespace_index = await client.get_namespace_index(profile.opcua.namespace_uris[0])
    browse_path = [f"{namespace_index}:{segment}" for segment in node_id.split("/") if segment]
    if not browse_path:
        msg = f"configured OPC-UA browse path is empty for profile {profile.id}"
        raise OpcUaConfiguredNodeReadError(msg)
    return await client.nodes.objects.get_child(browse_path)


async def run_opcua_read_only_adapter(
    *,
    profile_store_path: Path,
    events_store: EventStore,
    reader: OpcUaNodeReader | None = None,
    context_defaults: OpcUaEventContextDefaults | None = None,
    poll_index: int = 0,
    timestamp: datetime | None = None,
) -> OpcUaAdapterRunResult:
    if poll_index < 0:
        msg = "poll_index must be greater than or equal to 0"
        raise ValueError(msg)

    profiles = load_enabled_opcua_profiles(profile_store_path)
    node_reader = reader or AsyncuaOpcUaNodeReader()
    defaults = context_defaults or OpcUaEventContextDefaults()
    event_timestamp = timestamp or datetime.now(UTC)
    nodes_read = 0
    emitted_events = 0

    for profile in profiles:
        node_values = await node_reader.read_configured_nodes(profile)
        nodes_read += len(node_values)
        for node_value in node_values:
            event = build_process_measurement_event(
                profile,
                node_value,
                poll_index=poll_index,
                timestamp=event_timestamp,
                context_defaults=defaults,
            )
            events_store.append(event)
            emitted_events += 1

    return OpcUaAdapterRunResult(
        profiles_read=len(profiles),
        nodes_read=nodes_read,
        emitted_events=emitted_events,
        events_store_path=getattr(events_store, "path", None),
    )


def build_process_measurement_event(
    profile: ProtocolConnectionProfile,
    node_value: OpcUaNodeValue,
    *,
    poll_index: int,
    timestamp: datetime,
    context_defaults: OpcUaEventContextDefaults | None = None,
) -> EventEnvelope:
    defaults = context_defaults or OpcUaEventContextDefaults()
    node_key = _node_key(node_value.node_id)
    event_id = f"evt_opcua_{_identifier_key(profile.id)}_{node_key}_{poll_index:04d}"
    return EventEnvelope(
        event_id=event_id,
        event_type="process.measurement.recorded",
        schema_version="1.0.0",
        timestamp=timestamp,
        source=EventSource(
            system=f"opcua:{profile.id}",
            adapter="opcua-read-only-adapter",
            source_event_id=f"opcua:{profile.id}:{node_value.node_id}:poll:{poll_index:04d}",
        ),
        context=EventContext(
            site_id=defaults.site_id,
            area_id=defaults.area_id,
            line_id=defaults.line_id,
            asset_id=defaults.asset_id,
            batch_id=defaults.batch_id,
            work_order_id=defaults.work_order_id,
        ),
        payload=ProcessMeasurementPayload(
            signal_id=node_key,
            signal_name=_signal_name(node_key),
            tag_name=node_value.node_id,
            value=_numeric_node_value(profile, node_value.node_id, node_value.value),
            unit=defaults.unit,
            quality=node_value.quality,
        ),
        metadata=EventMetadata(
            simulated=defaults.simulated,
            trace_id=f"trace_opcua_{_identifier_key(profile.id)}_{poll_index:04d}",
        ),
    )


def _node_value(
    profile: ProtocolConnectionProfile,
    node_id: str,
    value: Any,
) -> OpcUaNodeValue:
    return OpcUaNodeValue(node_id=node_id, value=_numeric_node_value(profile, node_id, value))


def _numeric_node_value(
    profile: ProtocolConnectionProfile,
    node_id: str,
    value: Any,
) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        msg = (
            f"configured OPC-UA node {node_id} for profile {profile.id} returned "
            f"a nonnumeric value that cannot be normalized as a process measurement"
        )
        raise OpcUaConfiguredNodeReadError(msg)
    return float(value)


def _looks_like_opcua_node_id(value: str) -> bool:
    return (
        value.startswith("ns=")
        or value.startswith("i=")
        or value.startswith("s=")
        or value.startswith("g=")
        or value.startswith("b=")
    )


def _node_key(node_id: str) -> str:
    if ";s=" in node_id:
        node_id = node_id.rsplit(";s=", maxsplit=1)[1]
    elif "=" in node_id:
        node_id = node_id.rsplit("=", maxsplit=1)[1]
    return _identifier_key(node_id)


def _identifier_key(value: str) -> str:
    lowered = value.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", lowered).strip("_")
    return normalized or "unknown_node"


def _signal_name(signal_id: str) -> str:
    return " ".join(part.capitalize() for part in signal_id.split("_"))


def _redact_endpoint(endpoint: str) -> str:
    return SENSITIVE_URL_CREDENTIAL_PATTERN.sub(r"\1<redacted>@", endpoint)
