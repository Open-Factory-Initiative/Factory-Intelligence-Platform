from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from factory_events import ProtocolConnectionProfile
from factory_ingestion.bacnet_read_only_adapter import (
    BacnetAdapterRunResult,
    BacnetDeviceUnavailableError,
    BacnetEventContextDefaults,
    BacnetMissingObjectError,
    BacnetObjectReading,
    BacnetReadOnlyAdapterError,
    BacnetStaleReadingError,
    BacnetUnmappedObjectError,
    build_process_measurement_event,
    load_enabled_bacnet_profiles,
    run_bacnet_read_only_adapter,
)
from factory_ingestion.storage import JsonlEventStore

REPO_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"


class RecordingBacnetObjectReader:
    def __init__(
        self,
        readings: list[BacnetObjectReading],
        *,
        failure: Exception | None = None,
    ) -> None:
        self.readings = readings
        self.failure = failure
        self.calls: list[dict[str, object]] = []

    async def read_configured_objects(
        self,
        profile: ProtocolConnectionProfile,
    ) -> list[BacnetObjectReading]:
        assert profile.bacnet is not None
        assert profile.acquisition.poll_interval_seconds is not None
        self.calls.append(
            {
                "endpoint": profile.endpoint,
                "device_instance": profile.bacnet.device_instance,
                "network_number": profile.bacnet.network_number,
                "object_references": tuple(profile.bacnet.object_references),
                "poll_interval_seconds": profile.acquisition.poll_interval_seconds,
            }
        )
        if self.failure is not None:
            raise self.failure
        return self.readings


def _load_fixture(name: str) -> dict[str, object]:
    return json.loads((PROFILE_FIXTURES / name).read_text(encoding="utf-8"))


def _bacnet_profile_data(**updates: object) -> dict[str, object]:
    profile = _load_fixture("bacnet_connection_profile.json")
    profile.update({"enabled": True, "health_state": "unknown"})
    profile.update(updates)
    return profile


def _write_profiles(path: Path, profiles: list[dict[str, object]]) -> None:
    path.write_text(json.dumps(profiles), encoding="utf-8")


def test_load_enabled_bacnet_profiles_reads_only_enabled_bacnet_profiles(
    tmp_path: Path,
) -> None:
    store_path = tmp_path / "connection_profiles.json"
    disabled_bacnet = _bacnet_profile_data(
        id="disabled-bacnet",
        enabled=False,
        health_state="disabled",
    )
    enabled_mqtt = _load_fixture("mqtt_connection_profile.json")
    enabled_bacnet = _bacnet_profile_data(id="enabled-bacnet")
    _write_profiles(store_path, [disabled_bacnet, enabled_mqtt, enabled_bacnet])

    profiles = load_enabled_bacnet_profiles(store_path)

    assert [profile.id for profile in profiles] == ["enabled-bacnet"]
    assert profiles[0].protocol == "bacnet"


def test_bacnet_adapter_reads_configured_objects_and_emits_factory_events(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    profile = _bacnet_profile_data()
    disabled_bacnet = _bacnet_profile_data(
        id="disabled-bacnet",
        enabled=False,
        health_state="disabled",
    )
    enabled_mqtt = _load_fixture("mqtt_connection_profile.json")
    _write_profiles(profile_store_path, [disabled_bacnet, enabled_mqtt, profile])
    events_store = JsonlEventStore(tmp_path / "events.jsonl")
    reader = RecordingBacnetObjectReader(
        [
            BacnetObjectReading(
                object_reference="analogInput:1.presentValue",
                object_name="Cleanroom Temperature",
                value=21.4,
                unit="degC",
                read_at=datetime(2026, 5, 25, 12, 0, tzinfo=UTC),
            ),
            BacnetObjectReading(
                object_reference="analogInput:2.presentValue",
                object_name="Cleanroom Relative Humidity",
                value=48.2,
                unit="percent",
                read_at=datetime(2026, 5, 25, 12, 0, tzinfo=UTC),
            ),
        ]
    )

    result = asyncio.run(
        run_bacnet_read_only_adapter(
            profile_store_path=profile_store_path,
            events_store=events_store,
            object_reader=reader,
            context_defaults=BacnetEventContextDefaults(
                site_id="site_demo",
                area_id="area_packaging",
                line_id="line_1",
                asset_id="asset_cleanroom_1",
                simulated=True,
            ),
            poll_index=4,
            timestamp=datetime(2026, 5, 25, 12, 0, tzinfo=UTC),
            max_reading_age_seconds=60,
        )
    )

    assert result == BacnetAdapterRunResult(
        profiles_read=1,
        objects_read=2,
        emitted_events=2,
        events_store_path=events_store.path,
    )
    assert reader.calls == [
        {
            "endpoint": "192.0.2.20:47808",
            "device_instance": 12001,
            "network_number": 10,
            "object_references": (
                "analogInput:1.presentValue",
                "analogInput:2.presentValue",
            ),
            "poll_interval_seconds": 30.0,
        }
    ]

    stored_events = events_store.list_events()
    assert len(stored_events) == 2
    assert {event.event_type for event in stored_events} == {"process.measurement.recorded"}
    assert {event.source.adapter for event in stored_events} == {"bacnet-read-only-adapter"}
    assert {event.source.system for event in stored_events} == {"bacnet:conn_bacnet_hvac_line_1"}
    assert {
        event.source.source_event_id for event in stored_events
    } == {
        "bacnet:conn_bacnet_hvac_line_1:network:10:device:12001@192.0.2.20:47808:"
        "analogInput:1.presentValue:poll:0004",
        "bacnet:conn_bacnet_hvac_line_1:network:10:device:12001@192.0.2.20:47808:"
        "analogInput:2.presentValue:poll:0004",
    }
    assert {event.payload.tag_name for event in stored_events} == {
        "analogInput:1.presentValue",
        "analogInput:2.presentValue",
    }
    assert {event.payload.unit for event in stored_events} == {"degC", "percent"}
    assert {event.context.asset_id for event in stored_events} == {"asset_cleanroom_1"}
    assert {event.metadata.simulated for event in stored_events} == {True}


def test_bacnet_event_mapping_captures_object_source_and_units() -> None:
    profile = ProtocolConnectionProfile.model_validate(_bacnet_profile_data())

    event = build_process_measurement_event(
        profile,
        BacnetObjectReading(
            object_reference="analogInput:7.presentValue",
            object_name="Room Differential Pressure",
            value=0.13,
            unit="inH2O",
        ),
        poll_index=2,
        timestamp=datetime(2026, 5, 25, 13, 0, tzinfo=UTC),
        context_defaults=BacnetEventContextDefaults(
            site_id="site",
            area_id="area",
            line_id="line",
        ),
    )

    assert event.event_id == (
        "evt_bacnet_conn_bacnet_hvac_line_1_analoginput_7_presentvalue_0002"
    )
    assert event.source.source_event_id == (
        "bacnet:conn_bacnet_hvac_line_1:network:10:device:12001@192.0.2.20:47808:"
        "analogInput:7.presentValue:poll:0002"
    )
    assert event.payload.signal_id == "analoginput_7_presentvalue"
    assert event.payload.signal_name == "Room Differential Pressure"
    assert event.payload.tag_name == "analogInput:7.presentValue"
    assert event.payload.value == 0.13
    assert event.payload.unit == "inH2O"


def test_bacnet_adapter_reports_unavailable_device_clearly(tmp_path: Path) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    _write_profiles(profile_store_path, [_bacnet_profile_data(endpoint="192.0.2.99:47808")])
    reader = RecordingBacnetObjectReader([], failure=ConnectionError("udp timeout"))

    with pytest.raises(BacnetReadOnlyAdapterError) as exc_info:
        asyncio.run(
            run_bacnet_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                object_reader=reader,
            )
        )

    assert isinstance(exc_info.value, BacnetDeviceUnavailableError)
    assert "192.0.2.99:47808" in str(exc_info.value)
    assert "conn_bacnet_hvac_line_1" in str(exc_info.value)


def test_bacnet_adapter_reports_missing_configured_object_clearly(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    _write_profiles(profile_store_path, [_bacnet_profile_data()])
    reader = RecordingBacnetObjectReader(
        [],
        failure=BacnetMissingObjectError(
            "failed to read configured BACnet object analogInput:99.presentValue"
        ),
    )

    with pytest.raises(BacnetMissingObjectError) as exc_info:
        asyncio.run(
            run_bacnet_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                object_reader=reader,
            )
        )

    assert "analogInput:99.presentValue" in str(exc_info.value)
    assert "configured BACnet object" in str(exc_info.value)


def test_bacnet_adapter_rejects_unconfigured_object_reference(tmp_path: Path) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    _write_profiles(profile_store_path, [_bacnet_profile_data()])
    reader = RecordingBacnetObjectReader(
        [
            BacnetObjectReading(
                object_reference="analogInput:99.presentValue",
                object_name="Unmapped Object",
                value=1.0,
                unit="unknown",
            )
        ]
    )

    with pytest.raises(BacnetUnmappedObjectError) as exc_info:
        asyncio.run(
            run_bacnet_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                object_reader=reader,
            )
        )

    assert "analogInput:99.presentValue" in str(exc_info.value)
    assert "not configured" in str(exc_info.value)


def test_bacnet_adapter_reports_stale_reading_clearly(tmp_path: Path) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    _write_profiles(profile_store_path, [_bacnet_profile_data()])
    reader = RecordingBacnetObjectReader(
        [
            BacnetObjectReading(
                object_reference="analogInput:1.presentValue",
                value=21.4,
                unit="degC",
                read_at=datetime(2026, 5, 25, 11, 58, tzinfo=UTC),
            )
        ]
    )

    with pytest.raises(BacnetStaleReadingError) as exc_info:
        asyncio.run(
            run_bacnet_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                object_reader=reader,
                timestamp=datetime(2026, 5, 25, 12, 0, tzinfo=UTC),
                max_reading_age_seconds=30,
            )
        )

    assert "stale reading" in str(exc_info.value)
    assert "30 seconds" in str(exc_info.value)


def test_bacnet_adapter_reports_nonnumeric_reading_clearly() -> None:
    profile = ProtocolConnectionProfile.model_validate(_bacnet_profile_data())

    with pytest.raises(BacnetMissingObjectError) as exc_info:
        build_process_measurement_event(
            profile,
            BacnetObjectReading(
                object_reference="analogInput:1.presentValue",
                value=True,
                unit="unknown",
            ),
            poll_index=0,
            timestamp=datetime(2026, 5, 25, 13, 0, tzinfo=UTC),
        )

    assert "nonnumeric value" in str(exc_info.value)


def test_bacnet_adapter_has_no_write_or_commandable_property_surface() -> None:
    adapter_source = (
        REPO_ROOT
        / "services"
        / "ingestion"
        / "factory_ingestion"
        / "bacnet_read_only_adapter.py"
    ).read_text(encoding="utf-8")

    assert "def write" not in adapter_source
    assert ".write" not in adapter_source
    assert "write_property" not in adapter_source
    assert "commandable" not in adapter_source.lower()
