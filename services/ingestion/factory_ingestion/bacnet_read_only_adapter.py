from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal, Protocol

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


class BacnetReadOnlyAdapterError(RuntimeError):
    """Base error for read-only BACnet adapter failures."""


class BacnetConnectionProfilesStoreError(BacnetReadOnlyAdapterError):
    """Raised when the configured connection profile store cannot be read."""


class BacnetDeviceUnavailableError(BacnetReadOnlyAdapterError):
    """Raised when a configured BACnet/IP device cannot be reached."""


class BacnetMissingObjectError(BacnetReadOnlyAdapterError):
    """Raised when a configured BACnet object/property cannot be read."""


class BacnetStaleReadingError(BacnetReadOnlyAdapterError):
    """Raised when a configured BACnet object reading is stale."""


class BacnetUnmappedObjectError(BacnetReadOnlyAdapterError):
    """Raised when a BACnet reading is outside the configured object list."""


@dataclass(frozen=True)
class BacnetObjectReading:
    object_reference: str
    value: float | int
    unit: str
    object_name: str | None = None
    quality: Literal["good", "uncertain", "bad"] = "good"
    read_at: datetime | None = None
    stale: bool = False


class BacnetObjectReader(Protocol):
    async def read_configured_objects(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[BacnetObjectReading]:
        """Read only the BACnet objects configured on the supplied profile."""


@dataclass(frozen=True)
class BacnetEventContextDefaults:
    site_id: str = "unmapped_site"
    area_id: str = "unmapped_area"
    line_id: str = "unmapped_line"
    asset_id: str | None = None
    batch_id: str | None = None
    work_order_id: str | None = None
    simulated: bool = False


@dataclass(frozen=True)
class BacnetAdapterRunResult:
    profiles_read: int
    objects_read: int
    emitted_events: int
    events_store_path: Path | None


class UnconfiguredBacnetObjectReader:
    async def read_configured_objects(
        self,
        profile: ProtocolConnectionProfile,
    ) -> Sequence[BacnetObjectReading]:
        msg = (
            f"no BACnet/IP object reader is configured for profile {profile.id} "
            f"at {profile.endpoint}"
        )
        raise BacnetDeviceUnavailableError(msg)


def load_enabled_bacnet_profiles(profile_store_path: Path) -> list[ProtocolConnectionProfile]:
    if not profile_store_path.exists():
        return []

    try:
        raw_profiles = json.loads(profile_store_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        msg = f"connection profile store is not valid JSON: {profile_store_path}"
        raise BacnetConnectionProfilesStoreError(msg) from exc

    if not isinstance(raw_profiles, list):
        msg = f"connection profile store must contain a list: {profile_store_path}"
        raise BacnetConnectionProfilesStoreError(msg)

    profiles: list[ProtocolConnectionProfile] = []
    for raw_profile in raw_profiles:
        if not isinstance(raw_profile, dict):
            msg = "connection profile store entries must be JSON objects"
            raise BacnetConnectionProfilesStoreError(msg)
        profile = validate_connection_profile(raw_profile)
        if profile.protocol == "bacnet" and profile.enabled:
            profiles.append(profile)
    return profiles


async def run_bacnet_read_only_adapter(
    *,
    profile_store_path: Path,
    events_store: EventStore,
    object_reader: BacnetObjectReader | None = None,
    context_defaults: BacnetEventContextDefaults | None = None,
    poll_index: int = 0,
    timestamp: datetime | None = None,
    max_reading_age_seconds: float | None = None,
) -> BacnetAdapterRunResult:
    if poll_index < 0:
        msg = "poll_index must be greater than or equal to 0"
        raise ValueError(msg)
    if max_reading_age_seconds is not None and max_reading_age_seconds <= 0:
        msg = "max_reading_age_seconds must be greater than 0 when provided"
        raise ValueError(msg)

    profiles = load_enabled_bacnet_profiles(profile_store_path)
    reader = object_reader or UnconfiguredBacnetObjectReader()
    defaults = context_defaults or BacnetEventContextDefaults()
    event_timestamp = timestamp or datetime.now(UTC)
    objects_read = 0
    emitted_events = 0

    for profile in profiles:
        try:
            readings = await reader.read_configured_objects(profile)
        except BacnetReadOnlyAdapterError:
            raise
        except (ConnectionError, TimeoutError) as exc:
            msg = (
                f"unable to read BACnet/IP device {profile.endpoint} "
                f"for profile {profile.id}: {exc}"
            )
            raise BacnetDeviceUnavailableError(msg) from exc

        objects_read += len(readings)
        for reading in readings:
            _ensure_configured_object(profile, reading.object_reference)
            _ensure_fresh_reading(
                profile,
                reading,
                event_timestamp=event_timestamp,
                max_reading_age_seconds=max_reading_age_seconds,
            )
            event = build_process_measurement_event(
                profile,
                reading,
                poll_index=poll_index,
                timestamp=event_timestamp,
                context_defaults=defaults,
            )
            events_store.append(event)
            emitted_events += 1

    return BacnetAdapterRunResult(
        profiles_read=len(profiles),
        objects_read=objects_read,
        emitted_events=emitted_events,
        events_store_path=getattr(events_store, "path", None),
    )


def build_process_measurement_event(
    profile: ProtocolConnectionProfile,
    reading: BacnetObjectReading,
    *,
    poll_index: int,
    timestamp: datetime,
    context_defaults: BacnetEventContextDefaults | None = None,
) -> EventEnvelope:
    defaults = context_defaults or BacnetEventContextDefaults()
    object_key = _object_key(reading.object_reference)
    return EventEnvelope(
        event_id=f"evt_bacnet_{_identifier_key(profile.id)}_{object_key}_{poll_index:04d}",
        event_type="process.measurement.recorded",
        schema_version="1.0.0",
        timestamp=timestamp,
        source=EventSource(
            system=f"bacnet:{profile.id}",
            adapter="bacnet-read-only-adapter",
            source_event_id=(
                f"bacnet:{profile.id}:{_device_descriptor(profile)}:"
                f"{reading.object_reference}:poll:{poll_index:04d}"
            ),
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
            signal_id=object_key,
            signal_name=reading.object_name or _signal_name(object_key),
            tag_name=reading.object_reference,
            value=_numeric_reading_value(profile, reading),
            unit=reading.unit,
            quality=reading.quality,
        ),
        metadata=EventMetadata(
            simulated=defaults.simulated,
            trace_id=f"trace_bacnet_{_identifier_key(profile.id)}_{poll_index:04d}",
        ),
    )


def _ensure_configured_object(
    profile: ProtocolConnectionProfile,
    object_reference: str,
) -> None:
    if profile.bacnet is None:
        msg = f"BACnet profile {profile.id} is missing its bacnet config block."
        raise BacnetUnmappedObjectError(msg)
    if object_reference in profile.bacnet.object_references:
        return
    msg = (
        f"BACnet object {object_reference} is not configured for profile {profile.id}"
    )
    raise BacnetUnmappedObjectError(msg)


def _ensure_fresh_reading(
    profile: ProtocolConnectionProfile,
    reading: BacnetObjectReading,
    *,
    event_timestamp: datetime,
    max_reading_age_seconds: float | None,
) -> None:
    if reading.stale:
        msg = (
            f"BACnet object {reading.object_reference} for profile {profile.id} "
            "returned a stale reading"
        )
        raise BacnetStaleReadingError(msg)
    if max_reading_age_seconds is None or reading.read_at is None:
        return
    if reading.read_at.tzinfo is None or reading.read_at.utcoffset() != UTC.utcoffset(
        reading.read_at
    ):
        msg = (
            f"BACnet object {reading.object_reference} for profile {profile.id} "
            "returned a read_at timestamp that is not timezone-aware UTC"
        )
        raise BacnetStaleReadingError(msg)
    max_age = timedelta(seconds=max_reading_age_seconds)
    if event_timestamp - reading.read_at > max_age:
        msg = (
            f"BACnet object {reading.object_reference} for profile {profile.id} "
            f"returned a stale reading older than {max_reading_age_seconds:g} seconds"
        )
        raise BacnetStaleReadingError(msg)


def _numeric_reading_value(
    profile: ProtocolConnectionProfile,
    reading: BacnetObjectReading,
) -> float:
    if isinstance(reading.value, bool) or not isinstance(reading.value, int | float):
        msg = (
            f"BACnet object {reading.object_reference} for profile {profile.id} "
            "returned a nonnumeric value that cannot be normalized as a process measurement"
        )
        raise BacnetMissingObjectError(msg)
    return float(reading.value)


def _device_descriptor(profile: ProtocolConnectionProfile) -> str:
    if profile.bacnet is None:
        return "unknown_device"
    if profile.bacnet.network_number is None:
        return f"device:{profile.bacnet.device_instance}@{profile.endpoint}"
    return (
        f"network:{profile.bacnet.network_number}:"
        f"device:{profile.bacnet.device_instance}@{profile.endpoint}"
    )


def _object_key(object_reference: str) -> str:
    return _identifier_key(object_reference)


def _identifier_key(value: str) -> str:
    lowered = value.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", lowered).strip("_")
    return normalized or "unknown_object"


def _signal_name(signal_id: str) -> str:
    return " ".join(part.capitalize() for part in signal_id.split("_"))
