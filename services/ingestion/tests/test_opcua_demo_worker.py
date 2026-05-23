from __future__ import annotations

import asyncio
import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest
from factory_ingestion.opcua_demo_worker import (
    DEFAULT_OPCUA_ENDPOINT,
    OpcUaDemoServerUnavailableError,
    build_events_from_snapshot,
    read_demo_snapshot,
    run_opcua_demo_worker,
)
from factory_ingestion.opcua_demo_worker import (
    main as opcua_worker_cli_main,
)
from factory_ingestion.storage import JsonlEventStore
from factory_simulator.opcua_demo import DEMO_OPC_UA_NODES
from factory_simulator.opcua_server import run_server


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _normal_snapshot() -> dict[str, object]:
    return {node.tag_name: node.value for node in DEMO_OPC_UA_NODES}


def test_opcua_demo_snapshot_maps_to_valid_factory_events() -> None:
    events = build_events_from_snapshot(
        _normal_snapshot(),
        poll_index=0,
        timestamp=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        include_context_events=True,
    )

    assert [event.event_type for event in events] == [
        "production.work_order.started",
        "production.batch.started",
        "process.measurement.recorded",
        "process.measurement.recorded",
        "process.measurement.recorded",
        "quality.measurement.recorded",
    ]
    assert {event.context.site_id for event in events} == {"greenville_demo_site"}
    assert {event.context.line_id for event in events} == {"line_2"}
    assert {event.context.work_order_id for event in events} == {"WO-DEMO-1007"}

    work_order = events[0]
    assert work_order.payload.product_id == "ofi_demo_beverage"
    assert work_order.payload.product_name == "OFI Demo Beverage"
    assert work_order.context.batch_id == "BATCH-DEMO-1007"

    process_events = [
        event for event in events if event.event_type == "process.measurement.recorded"
    ]
    assert {event.payload.tag_name for event in process_events} == {
        "filler_f_201.fill_weight",
        "filler_f_201.filler_nozzle_pressure",
        "line_2.line_speed",
    }
    assert {event.context.asset_id for event in process_events} == {"filler_f_201", "line_2"}

    quality_event = events[-1]
    assert quality_event.context.asset_id == "checkweigher_cw_201"
    assert quality_event.payload.measurement_name == "Final Fill Weight"
    assert quality_event.payload.result_status == "pass"


def test_opcua_demo_worker_writes_polled_events_to_jsonl_store(tmp_path: Path) -> None:
    async def fake_reader(endpoint_url: str) -> dict[str, object]:
        assert endpoint_url == DEFAULT_OPCUA_ENDPOINT
        return _normal_snapshot()

    store = JsonlEventStore(tmp_path / "opcua_events.jsonl")

    result = asyncio.run(
        run_opcua_demo_worker(
            endpoint_url=DEFAULT_OPCUA_ENDPOINT,
            events_store=store,
            poll_count=2,
            poll_interval_seconds=0,
            reader=fake_reader,
            start_time=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
        )
    )

    stored_events = store.list_events()
    assert result.emitted_count == 10
    assert result.poll_count == 2
    assert result.poll_interval_seconds == 0
    assert len(stored_events) == 10
    assert sum(event.event_type == "process.measurement.recorded" for event in stored_events) == 6
    assert sum(event.event_type == "quality.measurement.recorded" for event in stored_events) == 2
    assert any(event.event_type == "production.work_order.started" for event in stored_events)
    assert any(event.event_type == "production.batch.started" for event in stored_events)


def test_opcua_demo_worker_reports_unavailable_server_clearly(tmp_path: Path) -> None:
    async def failing_reader(endpoint_url: str) -> dict[str, object]:
        raise ConnectionError("connection refused")

    with pytest.raises(OpcUaDemoServerUnavailableError) as exc_info:
        asyncio.run(
            run_opcua_demo_worker(
                endpoint_url="opc.tcp://127.0.0.1:9/ofi/demo",
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                poll_count=1,
                poll_interval_seconds=0,
                reader=failing_reader,
            )
        )

    assert "unable to read OPC UA demo server" in str(exc_info.value)
    assert "opc.tcp://127.0.0.1:9/ofi/demo" in str(exc_info.value)


def test_opcua_demo_worker_cli_reports_unavailable_server(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    events_store = tmp_path / "events.jsonl"

    result = opcua_worker_cli_main(
        [
            "--endpoint",
            "opc.tcp://127.0.0.1:9/ofi/demo",
            "--events-store",
            str(events_store),
            "--poll-count",
            "1",
            "--poll-interval",
            "0",
        ]
    )

    captured = capsys.readouterr()
    assert result == 2
    assert "opc ua demo ingestion error:" in captured.err
    assert "unable to read OPC UA demo server" in captured.err


def test_opcua_demo_worker_reads_local_demo_server(tmp_path: Path) -> None:
    pytest.importorskip("asyncua")

    async def exercise_worker() -> None:
        port = _free_port()
        ready = asyncio.Event()
        stop = asyncio.Event()
        server_task = asyncio.create_task(
            run_server(
                host="127.0.0.1",
                port=port,
                endpoint_path="/ofi/worker-test",
                ready_event=ready,
                stop_event=stop,
            )
        )
        store = JsonlEventStore(tmp_path / "opcua_events.jsonl")

        try:
            await asyncio.wait_for(ready.wait(), timeout=5)
            snapshot = await read_demo_snapshot(f"opc.tcp://127.0.0.1:{port}/ofi/worker-test")
            assert snapshot["filler_f_201.fill_weight"] == 500.12

            result = await run_opcua_demo_worker(
                endpoint_url=f"opc.tcp://127.0.0.1:{port}/ofi/worker-test",
                events_store=store,
                poll_count=1,
                poll_interval_seconds=0,
                start_time=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
            )
        finally:
            stop.set()
            await asyncio.wait_for(server_task, timeout=5)

        assert result.emitted_count == 6
        stored_events = store.list_events()
        assert len(stored_events) == 6
        assert {event.context.site_id for event in stored_events} == {"greenville_demo_site"}
        assert {event.context.work_order_id for event in stored_events} == {"WO-DEMO-1007"}

    asyncio.run(exercise_worker())
