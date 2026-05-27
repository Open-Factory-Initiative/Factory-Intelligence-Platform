from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from factory_events import validate_event
from factory_ingestion.bacnet_read_only_adapter import BacnetAdapterRunResult
from factory_ingestion.connector_worker import (
    ConnectorWorkerConfig,
    ConnectorWorkerRunners,
    parse_config,
    run_connector_once,
    run_connector_worker,
)
from factory_ingestion.ingest import EventStore
from factory_ingestion.mqtt_read_only_adapter import (
    MqttAdapterRunResult,
    MqttBrokerUnavailableError,
)
from factory_ingestion.opcua_read_only_adapter import OpcUaAdapterRunResult
from factory_ingestion.storage import JsonlEventStore

REPO_ROOT = Path(__file__).resolve().parents[3]
VALID_EVENT = REPO_ROOT / "packages" / "test-fixtures" / "valid-events" / (
    "process_measurement_recorded.json"
)
PROFILE_STORE = REPO_ROOT / "packages" / "test-fixtures" / "demo-factory-connection-profiles" / (
    "connection_profiles.json"
)


class RunnerRecorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Path, int, datetime]] = []

    async def opcua(
        self,
        profile_store_path: Path,
        events_store: EventStore,
        poll_index: int,
        timestamp: datetime,
    ) -> OpcUaAdapterRunResult:
        self.calls.append(("opcua", profile_store_path, poll_index, timestamp))
        events_store.append(_sample_event(f"evt_connector_worker_opcua_{poll_index:04d}"))
        return OpcUaAdapterRunResult(
            profiles_read=1,
            nodes_read=1,
            emitted_events=1,
            events_store_path=getattr(events_store, "path", None),
        )

    async def mqtt(
        self,
        profile_store_path: Path,
        events_store: EventStore,
        poll_index: int,
        timestamp: datetime,
    ) -> MqttAdapterRunResult:
        self.calls.append(("mqtt", profile_store_path, poll_index, timestamp))
        return MqttAdapterRunResult(
            profiles_read=1,
            messages_read=0,
            emitted_events=0,
            events_store_path=getattr(events_store, "path", None),
        )

    async def bacnet(
        self,
        profile_store_path: Path,
        events_store: EventStore,
        poll_index: int,
        timestamp: datetime,
    ) -> BacnetAdapterRunResult:
        self.calls.append(("bacnet", profile_store_path, poll_index, timestamp))
        return BacnetAdapterRunResult(
            profiles_read=0,
            objects_read=0,
            emitted_events=0,
            events_store_path=getattr(events_store, "path", None),
        )


def _sample_event(event_id: str):
    payload = json.loads(VALID_EVENT.read_text(encoding="utf-8"))
    payload["event_id"] = event_id
    payload["source"]["source_event_id"] = event_id
    return validate_event(payload)


def test_connector_once_runs_protocol_adapters_and_writes_to_configured_store(
    tmp_path: Path,
) -> None:
    events_store = JsonlEventStore(tmp_path / "events.jsonl")
    recorder = RunnerRecorder()
    timestamp = datetime(2026, 5, 27, 14, 0, tzinfo=UTC)

    result = asyncio.run(
        run_connector_once(
            profile_store_path=PROFILE_STORE,
            events_store=events_store,
            poll_index=3,
            timestamp=timestamp,
            runners=ConnectorWorkerRunners(
                opcua=recorder.opcua,
                mqtt=recorder.mqtt,
                bacnet=recorder.bacnet,
            ),
        )
    )

    assert result.poll_index == 3
    assert result.emitted_events == 1
    assert result.error_count == 0
    assert [call[0] for call in recorder.calls] == ["opcua", "mqtt", "bacnet"]
    assert {call[1] for call in recorder.calls} == {PROFILE_STORE}
    assert {call[2] for call in recorder.calls} == {3}
    assert events_store.get_event("evt_connector_worker_opcua_0003") is not None


def test_connector_worker_retries_source_unavailability_without_crashing(
    tmp_path: Path,
    caplog,
) -> None:
    events_store_path = tmp_path / "events.jsonl"
    attempts = {"opcua": 0}

    async def flaky_opcua(
        profile_store_path: Path,
        events_store: EventStore,
        poll_index: int,
        timestamp: datetime,
    ) -> OpcUaAdapterRunResult:
        attempts["opcua"] += 1
        if attempts["opcua"] == 1:
            raise MqttBrokerUnavailableError("demo broker unavailable")
        events_store.append(_sample_event(f"evt_connector_worker_retry_{poll_index:04d}"))
        return OpcUaAdapterRunResult(
            profiles_read=1,
            nodes_read=1,
            emitted_events=1,
            events_store_path=getattr(events_store, "path", None),
        )

    async def no_sleep(seconds: float) -> None:
        assert seconds == 0.01

    caplog.set_level(logging.WARNING, logger="factory_ingestion.connector_worker")

    result = asyncio.run(
        run_connector_worker(
            ConnectorWorkerConfig(
                profile_store_path=PROFILE_STORE,
                events_store_path=events_store_path,
                storage_backend="jsonl",
                poll_interval_seconds=0.01,
                max_iterations=2,
            ),
            runners=ConnectorWorkerRunners(
                opcua=flaky_opcua,
                mqtt=_empty_mqtt_runner,
                bacnet=_empty_bacnet_runner,
            ),
            sleep=no_sleep,
        )
    )

    assert result.iterations == 2
    assert result.error_count == 1
    assert result.emitted_events == 1
    assert attempts == {"opcua": 2}
    assert "source unavailable or invalid" in caplog.text
    assert JsonlEventStore(events_store_path).get_event("evt_connector_worker_retry_0001")


def test_connector_worker_uses_configured_sleep_interval(tmp_path: Path) -> None:
    slept: list[float] = []

    async def record_sleep(seconds: float) -> None:
        slept.append(seconds)

    result = asyncio.run(
        run_connector_worker(
            ConnectorWorkerConfig(
                profile_store_path=PROFILE_STORE,
                events_store_path=tmp_path / "events.jsonl",
                storage_backend="jsonl",
                poll_interval_seconds=2.5,
                max_iterations=2,
            ),
            runners=ConnectorWorkerRunners(
                opcua=_empty_opcua_runner,
                mqtt=_empty_mqtt_runner,
                bacnet=_empty_bacnet_runner,
            ),
            sleep=record_sleep,
        )
    )

    assert result.iterations == 2
    assert slept == [2.5]


def test_parse_config_prefers_connector_poll_interval_env(monkeypatch) -> None:
    monkeypatch.setenv("CONNECTOR_POLL_INTERVAL_SECONDS", "4.5")
    monkeypatch.setenv("CONNECTOR_INTERVAL_SECONDS", "99")

    config = parse_config(["--once"])

    assert config.poll_interval_seconds == 4.5
    assert config.max_iterations == 1


async def _empty_opcua_runner(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> OpcUaAdapterRunResult:
    return OpcUaAdapterRunResult(
        profiles_read=0,
        nodes_read=0,
        emitted_events=0,
        events_store_path=getattr(events_store, "path", None),
    )


async def _empty_mqtt_runner(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> BacnetAdapterRunResult:
    return BacnetAdapterRunResult(
        profiles_read=0,
        objects_read=0,
        emitted_events=0,
        events_store_path=getattr(events_store, "path", None),
    )


async def _empty_bacnet_runner(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> MqttAdapterRunResult:
    return MqttAdapterRunResult(
        profiles_read=0,
        messages_read=0,
        emitted_events=0,
        events_store_path=getattr(events_store, "path", None),
    )
