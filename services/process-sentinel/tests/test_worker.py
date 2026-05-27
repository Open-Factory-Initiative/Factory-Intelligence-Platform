from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from factory_events import EventEnvelope
from factory_ingestion.storage import JsonlEventStore
from factory_simulator import generate_events
from process_sentinel.models import SentinelRunResult
from process_sentinel.storage import SentinelStateStore
from process_sentinel.worker import (
    SentinelWorkerConfig,
    parse_config,
    run_sentinel_once,
    run_sentinel_worker,
)


class FlakyEventStore:
    def __init__(self, events: list[EventEnvelope]) -> None:
        self.events = events
        self.calls = 0

    def list_events(self) -> list[EventEnvelope]:
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("temporary event store outage")
        return self.events


class RecordingSentinelStore:
    def __init__(self) -> None:
        self.saved_results: list[SentinelRunResult] = []

    def save_run_result(self, result: SentinelRunResult) -> None:
        self.saved_results.append(result)


def test_sentinel_once_reads_events_and_writes_state(tmp_path: Path) -> None:
    events_store = JsonlEventStore(tmp_path / "events.jsonl")
    for event in generate_events("fill_weight_drift_demo", seed=120, count=30):
        events_store.append(event)
    sentinel_store = SentinelStateStore(tmp_path / "sentinel")

    summary = run_sentinel_once(events_store=events_store, sentinel_store=sentinel_store)

    assert summary.event_count == 70
    assert summary.detection_count == 1
    assert summary.evidence_count >= 2
    assert summary.recommendation_count == 1
    assert sentinel_store.list_detections()
    assert sentinel_store.list_evidence("det_fill_weight_gradual_drift")
    assert sentinel_store.list_recommendations(status="needs_review")


def test_sentinel_once_handles_empty_event_store(tmp_path: Path) -> None:
    sentinel_store = SentinelStateStore(tmp_path / "sentinel")

    summary = run_sentinel_once(
        events_store=JsonlEventStore(tmp_path / "events.jsonl"),
        sentinel_store=sentinel_store,
    )

    assert summary.event_count == 0
    assert summary.detection_count == 0
    assert summary.evidence_count == 0
    assert summary.recommendation_count == 0
    assert sentinel_store.list_detections() == []
    assert sentinel_store.list_recommendations() == []


def test_scheduled_worker_uses_configured_interval(tmp_path: Path) -> None:
    slept: list[float] = []

    async def record_sleep(seconds: float) -> None:
        slept.append(seconds)

    result = asyncio.run(
        run_sentinel_worker(
            SentinelWorkerConfig(
                events_store_path=tmp_path / "events.jsonl",
                state_dir=tmp_path / "sentinel",
                storage_backend="jsonl",
                run_interval_seconds=2.5,
                max_iterations=2,
            ),
            sleep=record_sleep,
        )
    )

    assert result.iterations == 2
    assert result.error_count == 0
    assert slept == [2.5]


def test_scheduled_worker_logs_and_retries_transient_storage_errors(
    caplog,
) -> None:
    events = generate_events("normal", seed=42, count=6)
    event_store = FlakyEventStore(events)
    sentinel_store = RecordingSentinelStore()

    async def no_sleep(seconds: float) -> None:
        assert seconds == 0.01

    caplog.set_level(logging.WARNING, logger="process_sentinel.worker")
    result = asyncio.run(
        run_sentinel_worker(
            SentinelWorkerConfig(
                storage_backend="jsonl",
                run_interval_seconds=0.01,
                max_iterations=2,
            ),
            events_store=event_store,
            sentinel_store=sentinel_store,
            sleep=no_sleep,
        )
    )

    assert result.iterations == 2
    assert result.error_count == 1
    assert event_store.calls == 2
    assert len(sentinel_store.saved_results) == 1
    assert "will retry on next interval" in caplog.text


def test_parse_config_prefers_sentinel_run_interval_env(monkeypatch) -> None:
    monkeypatch.setenv("SENTINEL_RUN_INTERVAL_SECONDS", "7.5")
    monkeypatch.setenv("SENTINEL_INTERVAL_SECONDS", "99")

    config = parse_config(["--once"])

    assert config.run_interval_seconds == 7.5
    assert config.max_iterations == 1
