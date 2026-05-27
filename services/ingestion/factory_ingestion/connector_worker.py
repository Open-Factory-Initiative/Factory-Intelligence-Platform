from __future__ import annotations

import argparse
import asyncio
import logging
import os
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from factory_ingestion.bacnet_read_only_adapter import (
    BacnetAdapterRunResult,
    BacnetReadOnlyAdapterError,
    run_bacnet_read_only_adapter,
)
from factory_ingestion.ingest import EventStore
from factory_ingestion.mqtt_read_only_adapter import (
    MqttAdapterRunResult,
    MqttReadOnlyAdapterError,
    run_mqtt_read_only_adapter,
)
from factory_ingestion.opcua_read_only_adapter import (
    OpcUaAdapterRunResult,
    OpcUaReadOnlyAdapterError,
    run_opcua_read_only_adapter,
)
from factory_ingestion.storage import event_store_from_config

LOGGER = logging.getLogger(__name__)
DEFAULT_PROFILE_STORE = Path(".local/storage/connection_profiles.json")
DEFAULT_EVENTS_STORE = Path(".local/storage/events.jsonl")
DEFAULT_POLL_INTERVAL_SECONDS = 30.0


class ProtocolAdapterResult(Protocol):
    profiles_read: int
    emitted_events: int


AdapterRunResult = OpcUaAdapterRunResult | MqttAdapterRunResult | BacnetAdapterRunResult
AdapterRunner = Callable[[Path, EventStore, int, datetime], Awaitable[AdapterRunResult]]
SleepCallable = Callable[[float], Awaitable[None]]


@dataclass(frozen=True)
class ConnectorWorkerConfig:
    profile_store_path: Path = DEFAULT_PROFILE_STORE
    events_store_path: Path = DEFAULT_EVENTS_STORE
    storage_backend: str | None = None
    database_url: str | None = None
    poll_interval_seconds: float = DEFAULT_POLL_INTERVAL_SECONDS
    max_iterations: int | None = None


@dataclass(frozen=True)
class ProtocolRunSummary:
    protocol: str
    profiles_read: int = 0
    records_read: int = 0
    emitted_events: int = 0
    error: str | None = None


@dataclass(frozen=True)
class ConnectorWorkerIterationSummary:
    poll_index: int
    protocol_runs: tuple[ProtocolRunSummary, ...]

    @property
    def emitted_events(self) -> int:
        return sum(run.emitted_events for run in self.protocol_runs)

    @property
    def error_count(self) -> int:
        return sum(1 for run in self.protocol_runs if run.error is not None)


@dataclass(frozen=True)
class ConnectorWorkerRunSummary:
    iterations: int
    protocol_runs: tuple[ProtocolRunSummary, ...] = field(default_factory=tuple)

    @property
    def emitted_events(self) -> int:
        return sum(run.emitted_events for run in self.protocol_runs)

    @property
    def error_count(self) -> int:
        return sum(1 for run in self.protocol_runs if run.error is not None)


async def _run_opcua_adapter(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> OpcUaAdapterRunResult:
    return await run_opcua_read_only_adapter(
        profile_store_path=profile_store_path,
        events_store=events_store,
        poll_index=poll_index,
        timestamp=timestamp,
    )


async def _run_mqtt_adapter(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> MqttAdapterRunResult:
    return await run_mqtt_read_only_adapter(
        profile_store_path=profile_store_path,
        events_store=events_store,
        poll_index=poll_index,
        timestamp=timestamp,
    )


async def _run_bacnet_adapter(
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
) -> BacnetAdapterRunResult:
    return await run_bacnet_read_only_adapter(
        profile_store_path=profile_store_path,
        events_store=events_store,
        poll_index=poll_index,
        timestamp=timestamp,
    )


@dataclass(frozen=True)
class ConnectorWorkerRunners:
    opcua: AdapterRunner = _run_opcua_adapter
    mqtt: AdapterRunner = _run_mqtt_adapter
    bacnet: AdapterRunner = _run_bacnet_adapter


async def run_connector_once(
    *,
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime | None = None,
    runners: ConnectorWorkerRunners | None = None,
    logger: logging.Logger | None = None,
) -> ConnectorWorkerIterationSummary:
    if poll_index < 0:
        msg = "poll_index must be greater than or equal to 0"
        raise ValueError(msg)

    resolved_runners = runners or ConnectorWorkerRunners()
    resolved_logger = logger or LOGGER
    event_timestamp = timestamp or datetime.now(UTC)
    protocol_runs: list[ProtocolRunSummary] = []

    for protocol, runner in _runner_sequence(resolved_runners):
        protocol_runs.append(
            await _run_protocol_adapter(
                protocol=protocol,
                runner=runner,
                profile_store_path=profile_store_path,
                events_store=events_store,
                poll_index=poll_index,
                timestamp=event_timestamp,
                logger=resolved_logger,
            )
        )

    summary = ConnectorWorkerIterationSummary(
        poll_index=poll_index,
        protocol_runs=tuple(protocol_runs),
    )
    resolved_logger.info(
        "connector worker poll complete: poll_index=%s emitted_events=%s errors=%s",
        summary.poll_index,
        summary.emitted_events,
        summary.error_count,
    )
    return summary


async def run_connector_worker(
    config: ConnectorWorkerConfig,
    *,
    runners: ConnectorWorkerRunners | None = None,
    sleep: SleepCallable = asyncio.sleep,
    logger: logging.Logger | None = None,
) -> ConnectorWorkerRunSummary:
    _validate_config(config)
    resolved_logger = logger or LOGGER
    events_store = event_store_from_config(
        events_store_path=config.events_store_path,
        database_url=config.database_url,
        storage_backend=config.storage_backend,
    )
    protocol_runs: list[ProtocolRunSummary] = []
    poll_index = 0

    while config.max_iterations is None or poll_index < config.max_iterations:
        iteration = await run_connector_once(
            profile_store_path=config.profile_store_path,
            events_store=events_store,
            poll_index=poll_index,
            runners=runners,
            logger=resolved_logger,
        )
        protocol_runs.extend(iteration.protocol_runs)
        poll_index += 1

        if config.max_iterations is not None and poll_index >= config.max_iterations:
            break
        await sleep(config.poll_interval_seconds)

    return ConnectorWorkerRunSummary(
        iterations=poll_index,
        protocol_runs=tuple(protocol_runs),
    )


def parse_config(argv: Sequence[str] | None = None) -> ConnectorWorkerConfig:
    parser = argparse.ArgumentParser(
        description="Run the read-only connector worker over configured connection profiles."
    )
    parser.add_argument(
        "--profile-store",
        default=os.getenv("FACTORY_CONNECTION_PROFILES_STORE", str(DEFAULT_PROFILE_STORE)),
        help="Path to the ProtocolConnectionProfile JSON store.",
    )
    parser.add_argument(
        "--events-store",
        default=os.getenv("FACTORY_EVENTS_STORE", str(DEFAULT_EVENTS_STORE)),
        help="JSONL event store path when FACTORY_STORAGE_BACKEND=jsonl.",
    )
    parser.add_argument(
        "--storage-backend",
        default=os.getenv("FACTORY_STORAGE_BACKEND"),
        help="Event store backend: jsonl or postgres.",
    )
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL"),
        help="Postgres database URL when FACTORY_STORAGE_BACKEND=postgres.",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=_poll_interval_from_env(),
        help="Seconds to wait between worker polls.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run one poll and exit.",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=None,
        help="Run a finite number of polls and exit. Intended for tests and smoke checks.",
    )
    args = parser.parse_args(argv)

    max_iterations = 1 if args.once else args.max_iterations
    return ConnectorWorkerConfig(
        profile_store_path=Path(args.profile_store),
        events_store_path=Path(args.events_store),
        storage_backend=args.storage_backend,
        database_url=args.database_url,
        poll_interval_seconds=args.poll_interval,
        max_iterations=max_iterations,
    )


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        config = parse_config(argv)
        asyncio.run(run_connector_worker(config))
    except KeyboardInterrupt:
        LOGGER.info("connector worker stopped")
        return 0
    except ValueError as exc:
        LOGGER.error("connector worker configuration error: %s", exc)
        return 2
    return 0


def _runner_sequence(
    runners: ConnectorWorkerRunners,
) -> tuple[tuple[str, AdapterRunner], ...]:
    return (
        ("opcua", runners.opcua),
        ("mqtt", runners.mqtt),
        ("bacnet", runners.bacnet),
    )


async def _run_protocol_adapter(
    *,
    protocol: str,
    runner: AdapterRunner,
    profile_store_path: Path,
    events_store: EventStore,
    poll_index: int,
    timestamp: datetime,
    logger: logging.Logger,
) -> ProtocolRunSummary:
    try:
        result = await runner(profile_store_path, events_store, poll_index, timestamp)
    except (OpcUaReadOnlyAdapterError, MqttReadOnlyAdapterError, BacnetReadOnlyAdapterError) as exc:
        logger.warning(
            "connector worker source unavailable or invalid: protocol=%s poll_index=%s error=%s",
            protocol,
            poll_index,
            exc,
        )
        return ProtocolRunSummary(protocol=protocol, error=str(exc))

    summary = _summary_from_result(protocol, result)
    logger.info(
        "connector worker protocol complete: protocol=%s profiles=%s records=%s emitted_events=%s",
        summary.protocol,
        summary.profiles_read,
        summary.records_read,
        summary.emitted_events,
    )
    return summary


def _summary_from_result(protocol: str, result: ProtocolAdapterResult) -> ProtocolRunSummary:
    records_read = 0
    if hasattr(result, "nodes_read"):
        records_read = int(result.nodes_read)
    elif hasattr(result, "messages_read"):
        records_read = int(result.messages_read)
    elif hasattr(result, "objects_read"):
        records_read = int(result.objects_read)
    return ProtocolRunSummary(
        protocol=protocol,
        profiles_read=result.profiles_read,
        records_read=records_read,
        emitted_events=result.emitted_events,
    )


def _poll_interval_from_env() -> float:
    raw_value = (
        os.getenv("CONNECTOR_POLL_INTERVAL_SECONDS")
        or os.getenv("CONNECTOR_INTERVAL_SECONDS")
        or str(DEFAULT_POLL_INTERVAL_SECONDS)
    )
    return float(raw_value)


def _validate_config(config: ConnectorWorkerConfig) -> None:
    if config.poll_interval_seconds < 0:
        msg = "poll_interval_seconds must be greater than or equal to 0"
        raise ValueError(msg)
    if config.max_iterations is not None and config.max_iterations <= 0:
        msg = "max_iterations must be greater than 0 when provided"
        raise ValueError(msg)


if __name__ == "__main__":
    raise SystemExit(main())
