from __future__ import annotations

import argparse
import os
from pathlib import Path

from factory_ingestion.storage import event_store_from_config

from process_sentinel.rules import run_sentinel
from process_sentinel.storage import sentinel_store_from_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Process Sentinel drift detection.")
    parser.add_argument("--events-store", type=Path, default=Path(".local/storage/events.jsonl"))
    parser.add_argument("--state-dir", type=Path, default=Path(".local/storage/sentinel"))
    parser.add_argument(
        "--storage-backend",
        choices=("jsonl", "postgres"),
        default=os.getenv("FACTORY_STORAGE_BACKEND", "jsonl"),
    )
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    args = parser.parse_args()

    events = event_store_from_config(
        events_store_path=args.events_store,
        database_url=args.database_url,
        storage_backend=args.storage_backend,
    ).list_events()
    result = run_sentinel(events)
    sentinel_store_from_config(
        state_dir=args.state_dir,
        database_url=args.database_url,
        storage_backend=args.storage_backend,
    ).save_run_result(result)

    print(
        "sentinel complete: "
        f"detections={len(result.detections)} "
        f"evidence={len(result.evidence_items)} "
        f"recommendations={len(result.recommendations)} "
        f"storage_backend={args.storage_backend}"
    )


if __name__ == "__main__":
    main()
