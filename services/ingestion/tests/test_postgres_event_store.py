from __future__ import annotations

import os
from pathlib import Path

import pytest
from factory_ingestion.storage import JsonlEventStore, PostgresEventStore, event_store_from_config
from factory_simulator import generate_events

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_SQL = REPO_ROOT / "services" / "ingestion" / "schema.sql"
TEST_DATABASE_URL = os.getenv("FACTORY_TEST_DATABASE_URL")


def test_event_store_from_config_keeps_jsonl_default(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("FACTORY_STORAGE_BACKEND", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    store = event_store_from_config(events_store_path=tmp_path / "events.jsonl")

    assert isinstance(store, JsonlEventStore)


def test_event_store_from_config_requires_database_url_for_postgres(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="DATABASE_URL is required"):
        event_store_from_config(storage_backend="postgres")


def test_schema_covers_postgres_event_and_sentinel_runtime_state() -> None:
    schema = SCHEMA_SQL.read_text(encoding="utf-8")

    required_terms = [
        "create table if not exists factory_events",
        "event_body jsonb not null",
        "create table if not exists detections",
        "create table if not exists evidence_items",
        "severity text not null default 'low'",
        "related_asset_ids jsonb not null default '[]'::jsonb",
        "related_batch_ids jsonb not null default '[]'::jsonb",
        "related_work_order_ids jsonb not null default '[]'::jsonb",
        "create table if not exists recommendations",
        "evidence_ids jsonb not null default '[]'::jsonb",
        "create table if not exists approval_decisions",
        "create table if not exists audit_events",
    ]

    for term in required_terms:
        assert term in schema


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set FACTORY_TEST_DATABASE_URL to run Postgres event store integration tests",
)
def test_postgres_event_store_appends_lists_gets_and_skips_duplicates() -> None:
    _reset_database(TEST_DATABASE_URL)
    store = PostgresEventStore(TEST_DATABASE_URL)
    events = generate_events("normal", seed=42, count=6)

    for event in events:
        store.append(event)
        store.append(event)

    assert [event.event_id for event in store.list_events()] == [
        event.event_id for event in events
    ]
    assert store.get_event(events[0].event_id) == events[0]
    assert store.get_event("missing") is None
    assert store.event_ids() == {event.event_id for event in events}


def _reset_database(database_url: str) -> None:
    import psycopg

    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
            cursor.execute(
                """
                truncate table
                    audit_events,
                    approval_decisions,
                    recommendations,
                    evidence_items,
                    detections,
                    factory_events
                cascade
                """
            )
