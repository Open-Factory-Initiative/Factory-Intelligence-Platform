from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from factory_events import (
    BatchEventPayload,
    EventContext,
    EventEnvelope,
    EventMetadata,
    EventSource,
    ProcessMeasurementPayload,
    QualityMeasurementPayload,
    WorkOrderEventPayload,
)
from factory_simulator.opcua_demo import (
    DEMO_OPC_UA_NODES,
    DEMO_PRODUCT_ID,
    DEMO_PRODUCT_NAME,
    OpcUaDemoNode,
)

from factory_ingestion.storage import EventStore, event_store_from_config

DEFAULT_OPCUA_ENDPOINT = "opc.tcp://localhost:4840/ofi/demo"
DEFAULT_OPCUA_POLL_COUNT = 6
DEFAULT_OPCUA_POLL_INTERVAL_SECONDS = 1.0

SnapshotReader = Callable[[str], Awaitable[dict[str, Any]]]


class OpcUaDemoWorkerError(RuntimeError):
    """Base error for the demo-only OPC UA ingestion worker."""


class OpcUaDemoServerUnavailableError(OpcUaDemoWorkerError):
    """Raised when the worker cannot read the configured demo OPC UA endpoint."""


@dataclass(frozen=True)
class OpcUaDemoIngestionResult:
    endpoint_url: str
    poll_count: int
    poll_interval_seconds: float
    emitted_count: int
    events_store_target: str


def _node_id(node: OpcUaDemoNode) -> str:
    return f"ns=2;s={node.node_id}"


def _nodes_by_tag() -> dict[str, OpcUaDemoNode]:
    return {node.tag_name: node for node in DEMO_OPC_UA_NODES}


def _signal_name(signal_id: str) -> str:
    return " ".join(part.capitalize() for part in signal_id.split("_"))


async def read_demo_snapshot(endpoint_url: str) -> dict[str, Any]:
    from asyncua import Client

    values: dict[str, Any] = {}
    try:
        async with Client(endpoint_url) as client:
            for node in DEMO_OPC_UA_NODES:
                values[node.tag_name] = await client.get_node(_node_id(node)).read_value()
    except Exception as exc:  # asyncua raises a mix of transport and status exceptions.
        msg = (
            "unable to read OPC UA demo server at "
            f"{endpoint_url}. Start it with "
            "`cd ../Demo-Factory && docker compose up -d --build` "
            "or verify DEMO_FACTORY_OPCUA_ENDPOINT."
        )
        raise OpcUaDemoServerUnavailableError(msg) from exc
    return values


def build_events_from_snapshot(
    snapshot: dict[str, Any],
    *,
    poll_index: int,
    timestamp: datetime,
    include_context_events: bool,
) -> list[EventEnvelope]:
    nodes_by_tag = _nodes_by_tag()
    source = EventSource(
        system="factory-simulator",
        adapter="opcua-demo-worker",
        source_event_id=f"opcua-demo-poll-{poll_index:04d}",
    )
    metadata = EventMetadata(simulated=True, trace_id=f"trace_opcua_demo_poll_{poll_index:04d}")
    events: list[EventEnvelope] = []

    if include_context_events:
        events.extend(
            _context_events(
                snapshot,
                timestamp=timestamp,
                source=source,
                metadata=metadata,
            )
        )

    for node in (node for node in DEMO_OPC_UA_NODES if node.category == "process"):
        signal_id = node.tag_name.split(".", maxsplit=1)[1]
        events.append(
            EventEnvelope(
                event_id=f"evt_opcua_demo_{signal_id}_{poll_index:04d}",
                event_type="process.measurement.recorded",
                schema_version="1.0.0",
                timestamp=timestamp,
                source=source.model_copy(
                    update={
                        "source_event_id": f"opcua:{_node_id(node)}:poll:{poll_index:04d}"
                    }
                ),
                context=_measurement_context(snapshot, asset_id=node.asset_id),
                payload=ProcessMeasurementPayload(
                    signal_id=signal_id,
                    signal_name=_signal_name(signal_id),
                    tag_name=node.tag_name,
                    value=float(snapshot[node.tag_name]),
                    unit=node.unit or "unknown",
                    quality="good",
                    normal_min=node.normal_min,
                    normal_max=node.normal_max,
                    target_value=node.target_value,
                ),
                metadata=metadata,
            )
        )

    quality_node = nodes_by_tag["checkweigher_cw_201.final_fill_weight"]
    quality_value = float(snapshot[quality_node.tag_name])
    quality_result = (
        "pass"
        if quality_node.normal_min <= quality_value <= quality_node.normal_max
        else "fail"
    )
    events.append(
        EventEnvelope(
            event_id=f"evt_opcua_demo_quality_final_fill_weight_{poll_index:04d}",
            event_type="quality.measurement.recorded",
            schema_version="1.0.0",
            timestamp=timestamp + timedelta(milliseconds=100),
            source=source.model_copy(
                update={
                    "source_event_id": f"opcua:{_node_id(quality_node)}:poll:{poll_index:04d}"
                }
            ),
            context=_measurement_context(snapshot, asset_id=quality_node.asset_id),
            payload=QualityMeasurementPayload(
                quality_check_type="inline_check",
                measurement_name="Final Fill Weight",
                value=quality_value,
                unit=quality_node.unit or "unknown",
                result_status=quality_result,
                result=quality_result,
                severity="high" if quality_result == "fail" else "low",
                spec_min=quality_node.normal_min,
                spec_max=quality_node.normal_max,
            ),
            metadata=metadata,
        )
    )

    return events


async def run_opcua_demo_worker(
    *,
    endpoint_url: str,
    events_store: EventStore,
    poll_count: int = DEFAULT_OPCUA_POLL_COUNT,
    poll_interval_seconds: float = DEFAULT_OPCUA_POLL_INTERVAL_SECONDS,
    reader: SnapshotReader = read_demo_snapshot,
    start_time: datetime | None = None,
) -> OpcUaDemoIngestionResult:
    if poll_count < 1:
        msg = "poll_count must be at least 1"
        raise ValueError(msg)
    if poll_interval_seconds < 0:
        msg = "poll_interval_seconds must be greater than or equal to 0"
        raise ValueError(msg)

    base_time = start_time or datetime.now(UTC)
    emitted_count = 0

    for poll_index in range(poll_count):
        try:
            snapshot = await reader(endpoint_url)
        except OpcUaDemoServerUnavailableError:
            raise
        except Exception as exc:
            msg = f"unable to read OPC UA demo server at {endpoint_url}: {exc}"
            raise OpcUaDemoServerUnavailableError(msg) from exc

        timestamp = base_time + timedelta(seconds=poll_index * poll_interval_seconds)
        events = build_events_from_snapshot(
            snapshot,
            poll_index=poll_index,
            timestamp=timestamp,
            include_context_events=poll_index == 0,
        )
        for event in events:
            events_store.append(event)
        emitted_count += len(events)

        if poll_index < poll_count - 1 and poll_interval_seconds > 0:
            await asyncio.sleep(poll_interval_seconds)

    return OpcUaDemoIngestionResult(
        endpoint_url=endpoint_url,
        poll_count=poll_count,
        poll_interval_seconds=poll_interval_seconds,
        emitted_count=emitted_count,
        events_store_target=_event_store_target(events_store),
    )


def format_opcua_demo_summary(result: OpcUaDemoIngestionResult) -> str:
    return "\n".join(
        [
            "opc ua demo ingestion summary",
            f"endpoint: {result.endpoint_url}",
            f"poll_count: {result.poll_count}",
            f"poll_interval_seconds: {result.poll_interval_seconds:g}",
            f"emitted_events: {result.emitted_count}",
            f"accepted_output: {result.events_store_target}",
            "demo_boundary: simulator-backed demo OPC UA source; not a production connector",
        ]
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read demo OPC UA tags into FactoryEvents.")
    parser.add_argument("--endpoint", default=DEFAULT_OPCUA_ENDPOINT)
    parser.add_argument(
        "--events-store",
        type=Path,
        default=Path(".local/storage/opcua_demo_events.jsonl"),
    )
    parser.add_argument(
        "--storage-backend",
        choices=("jsonl", "postgres"),
        default=None,
        help="Storage backend override. Defaults to FACTORY_STORAGE_BACKEND or jsonl.",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Postgres URL when storage backend is postgres. Defaults to DATABASE_URL.",
    )
    parser.add_argument("--poll-count", type=int, default=DEFAULT_OPCUA_POLL_COUNT)
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=DEFAULT_OPCUA_POLL_INTERVAL_SECONDS,
        help="Seconds between demo OPC UA polls.",
    )
    args = parser.parse_args(argv)

    try:
        result = asyncio.run(
            run_opcua_demo_worker(
                endpoint_url=args.endpoint,
                events_store=event_store_from_config(
                    events_store_path=args.events_store,
                    database_url=args.database_url,
                    storage_backend=args.storage_backend,
                ),
                poll_count=args.poll_count,
                poll_interval_seconds=args.poll_interval,
            )
        )
    except (OpcUaDemoWorkerError, ValueError) as exc:
        print(f"opc ua demo ingestion error: {exc}", file=sys.stderr)
        return 2

    print(format_opcua_demo_summary(result))
    return 0


def _event_store_target(events_store: EventStore) -> str:
    path = getattr(events_store, "path", None)
    if path is not None:
        return str(path)
    database_url = getattr(events_store, "database_url", None)
    if database_url is not None:
        return "postgres event store"
    return type(events_store).__name__


def _measurement_context(snapshot: dict[str, Any], *, asset_id: str | None) -> EventContext:
    return EventContext(
        site_id=str(snapshot["site_id"]),
        area_id=str(snapshot["area_id"]),
        line_id=str(snapshot["line_id"]),
        asset_id=asset_id,
        batch_id=str(snapshot["batch_id"]),
        work_order_id=str(snapshot["work_order_id"]),
    )


def _context_events(
    snapshot: dict[str, Any],
    *,
    timestamp: datetime,
    source: EventSource,
    metadata: EventMetadata,
) -> list[EventEnvelope]:
    context = EventContext(
        site_id=str(snapshot["site_id"]),
        area_id=str(snapshot["area_id"]),
        line_id=str(snapshot["line_id"]),
        batch_id=str(snapshot["batch_id"]),
        work_order_id=str(snapshot["work_order_id"]),
    )
    return [
        EventEnvelope(
            event_id="evt_opcua_demo_work_order_started",
            event_type="production.work_order.started",
            schema_version="1.0.0",
            timestamp=timestamp - timedelta(milliseconds=200),
            source=source.model_copy(update={"source_event_id": "opcua-demo-context-work-order"}),
            context=context,
            payload=WorkOrderEventPayload(
                work_order_id=str(snapshot["work_order_id"]),
                product_id=str(snapshot["product_id"]),
                product_name=str(snapshot["product_name"]),
                batch_id=str(snapshot["batch_id"]),
                lot_id=str(snapshot["batch_id"]),
                status="started",
            ),
            metadata=metadata,
        ),
        EventEnvelope(
            event_id="evt_opcua_demo_batch_started",
            event_type="production.batch.started",
            schema_version="1.0.0",
            timestamp=timestamp - timedelta(milliseconds=100),
            source=source.model_copy(update={"source_event_id": "opcua-demo-context-batch"}),
            context=context,
            payload=BatchEventPayload(
                batch_id=str(snapshot["batch_id"]),
                lot_id=str(snapshot["batch_id"]),
                product_id=str(snapshot.get("product_id", DEMO_PRODUCT_ID)),
                product_name=str(snapshot.get("product_name", DEMO_PRODUCT_NAME)),
                work_order_id=str(snapshot["work_order_id"]),
                status="started",
            ),
            metadata=metadata,
        ),
    ]


if __name__ == "__main__":
    raise SystemExit(main())
