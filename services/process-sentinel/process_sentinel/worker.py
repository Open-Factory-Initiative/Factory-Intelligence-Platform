from __future__ import annotations

import argparse
import asyncio
import logging
import os
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from factory_ingestion.storage import EventStore, event_store_from_config

from process_sentinel.models import SentinelRunResult
from process_sentinel.rules import run_sentinel
from process_sentinel.storage import SentinelStore, sentinel_store_from_config

LOGGER = logging.getLogger(__name__)
DEFAULT_EVENTS_STORE = Path(".local/storage/events.jsonl")
DEFAULT_STATE_DIR = Path(".local/storage/sentinel")
DEFAULT_RUN_INTERVAL_SECONDS = 60.0

SleepCallable = Callable[[float], Awaitable[None]]


@dataclass(frozen=True)
class SentinelWorkerConfig:
    events_store_path: Path = DEFAULT_EVENTS_STORE
    state_dir: Path = DEFAULT_STATE_DIR
    storage_backend: str | None = None
    database_url: str | None = None
    run_interval_seconds: float = DEFAULT_RUN_INTERVAL_SECONDS
    max_iterations: int | None = None


@dataclass(frozen=True)
class SentinelWorkerIterationSummary:
    run_index: int
    event_count: int = 0
    detection_count: int = 0
    evidence_count: int = 0
    recommendation_count: int = 0
    error: str | None = None


@dataclass(frozen=True)
class SentinelWorkerRunSummary:
    iterations: int
    runs: tuple[SentinelWorkerIterationSummary, ...] = field(default_factory=tuple)

    @property
    def error_count(self) -> int:
        return sum(1 for run in self.runs if run.error is not None)

    @property
    def detection_count(self) -> int:
        return sum(run.detection_count for run in self.runs)

    @property
    def evidence_count(self) -> int:
        return sum(run.evidence_count for run in self.runs)

    @property
    def recommendation_count(self) -> int:
        return sum(run.recommendation_count for run in self.runs)


def run_sentinel_once(
    *,
    events_store: EventStore,
    sentinel_store: SentinelStore,
    run_index: int = 0,
    logger: logging.Logger | None = None,
) -> SentinelWorkerIterationSummary:
    resolved_logger = logger or LOGGER
    resolved_logger.info("process sentinel run start: run_index=%s", run_index)

    events = events_store.list_events()
    result = run_sentinel(events)
    sentinel_store.save_run_result(result)
    summary = _summary_from_result(run_index, event_count=len(events), result=result)
    resolved_logger.info(
        "process sentinel run complete: "
        "run_index=%s events=%s detections=%s evidence=%s recommendations=%s",
        summary.run_index,
        summary.event_count,
        summary.detection_count,
        summary.evidence_count,
        summary.recommendation_count,
    )
    return summary


async def run_sentinel_worker(
    config: SentinelWorkerConfig,
    *,
    events_store: EventStore | None = None,
    sentinel_store: SentinelStore | None = None,
    sleep: SleepCallable = asyncio.sleep,
    logger: logging.Logger | None = None,
) -> SentinelWorkerRunSummary:
    _validate_config(config)
    resolved_logger = logger or LOGGER
    resolved_events_store = events_store or event_store_from_config(
        events_store_path=config.events_store_path,
        database_url=config.database_url,
        storage_backend=config.storage_backend,
    )
    resolved_sentinel_store = sentinel_store or sentinel_store_from_config(
        state_dir=config.state_dir,
        database_url=config.database_url,
        storage_backend=config.storage_backend,
    )
    runs: list[SentinelWorkerIterationSummary] = []
    run_index = 0

    while config.max_iterations is None or run_index < config.max_iterations:
        try:
            summary = run_sentinel_once(
                events_store=resolved_events_store,
                sentinel_store=resolved_sentinel_store,
                run_index=run_index,
                logger=resolved_logger,
            )
        except Exception as exc:
            summary = SentinelWorkerIterationSummary(run_index=run_index, error=str(exc))
            resolved_logger.warning(
                "process sentinel run failed; will retry on next interval: "
                "run_index=%s error=%s",
                run_index,
                exc,
            )
        runs.append(summary)
        run_index += 1

        if config.max_iterations is not None and run_index >= config.max_iterations:
            break
        await sleep(config.run_interval_seconds)

    return SentinelWorkerRunSummary(iterations=run_index, runs=tuple(runs))


def parse_config(argv: Sequence[str] | None = None) -> SentinelWorkerConfig:
    parser = argparse.ArgumentParser(
        description="Run the scheduled Process Sentinel worker."
    )
    parser.add_argument(
        "--events-store",
        type=Path,
        default=Path(os.getenv("FACTORY_EVENTS_STORE", str(DEFAULT_EVENTS_STORE))),
        help="JSONL event store path when FACTORY_STORAGE_BACKEND=jsonl.",
    )
    parser.add_argument(
        "--state-dir",
        type=Path,
        default=Path(os.getenv("SENTINEL_STATE_DIR", str(DEFAULT_STATE_DIR))),
        help="JSON state directory when FACTORY_STORAGE_BACKEND=jsonl.",
    )
    parser.add_argument(
        "--storage-backend",
        choices=("jsonl", "postgres"),
        default=os.getenv("FACTORY_STORAGE_BACKEND", "jsonl"),
    )
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    parser.add_argument(
        "--run-interval",
        type=float,
        default=_run_interval_from_env(),
        help="Seconds to wait between Sentinel runs.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run one Sentinel pass and exit.",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=None,
        help="Run a finite number of Sentinel passes and exit. Intended for tests.",
    )
    args = parser.parse_args(argv)

    max_iterations = 1 if args.once else args.max_iterations
    return SentinelWorkerConfig(
        events_store_path=args.events_store,
        state_dir=args.state_dir,
        storage_backend=args.storage_backend,
        database_url=args.database_url,
        run_interval_seconds=args.run_interval,
        max_iterations=max_iterations,
    )


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        config = parse_config(argv)
        asyncio.run(run_sentinel_worker(config))
    except KeyboardInterrupt:
        LOGGER.info("process sentinel worker stopped")
        return 0
    except ValueError as exc:
        LOGGER.error("process sentinel worker configuration error: %s", exc)
        return 2
    return 0


def _summary_from_result(
    run_index: int, *, event_count: int, result: SentinelRunResult
) -> SentinelWorkerIterationSummary:
    return SentinelWorkerIterationSummary(
        run_index=run_index,
        event_count=event_count,
        detection_count=len(result.detections),
        evidence_count=len(result.evidence_items),
        recommendation_count=len(result.recommendations),
    )


def _run_interval_from_env() -> float:
    raw_value = (
        os.getenv("SENTINEL_RUN_INTERVAL_SECONDS")
        or os.getenv("SENTINEL_INTERVAL_SECONDS")
        or str(DEFAULT_RUN_INTERVAL_SECONDS)
    )
    return float(raw_value)


def _validate_config(config: SentinelWorkerConfig) -> None:
    if config.run_interval_seconds < 0:
        msg = "run_interval_seconds must be greater than or equal to 0"
        raise ValueError(msg)
    if config.max_iterations is not None and config.max_iterations <= 0:
        msg = "max_iterations must be greater than 0 when provided"
        raise ValueError(msg)


if __name__ == "__main__":
    raise SystemExit(main())
