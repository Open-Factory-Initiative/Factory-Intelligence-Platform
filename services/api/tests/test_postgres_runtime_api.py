from __future__ import annotations

import os
from pathlib import Path

import pytest
from factory_api.main import create_app
from factory_ingestion.storage import PostgresEventStore
from factory_simulator import generate_events
from fastapi.testclient import TestClient
from process_sentinel import run_sentinel
from process_sentinel.storage import PostgresSentinelStateStore

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_SQL = REPO_ROOT / "services" / "ingestion" / "schema.sql"
TEST_DATABASE_URL = os.getenv("FACTORY_TEST_DATABASE_URL")


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set FACTORY_TEST_DATABASE_URL to run Postgres API integration tests",
)
def test_api_reads_events_and_updates_recommendations_from_postgres() -> None:
    _reset_database(TEST_DATABASE_URL)
    events = generate_events("fill_weight_drift_demo", seed=120, count=30)
    event_store = PostgresEventStore(TEST_DATABASE_URL)
    for event in events:
        event_store.append(event)
    sentinel_store = PostgresSentinelStateStore(TEST_DATABASE_URL)
    sentinel_store.save_run_result(run_sentinel(events))
    client = TestClient(
        create_app(storage_backend="postgres", database_url=TEST_DATABASE_URL)
    )

    events_response = client.get("/events?event_type=process.measurement.recorded")
    event_detail_response = client.get(f"/events/{events[0].event_id}")
    detections_response = client.get("/sentinel/detections")
    decision_response = client.post(
        "/recommendations/rec_fill_weight_gradual_drift/approve",
        json={
            "reviewer": "quality_engineer",
            "reason": "Evidence supports containment review.",
        },
    )
    audit_response = client.get("/recommendations/rec_fill_weight_gradual_drift/audit")

    assert events_response.status_code == 200
    assert len(events_response.json()) > 0
    assert event_detail_response.status_code == 200
    assert event_detail_response.json()["event_id"] == events[0].event_id
    assert detections_response.status_code == 200
    assert detections_response.json()[0]["detection_id"] == "det_fill_weight_gradual_drift"
    assert decision_response.status_code == 200
    assert decision_response.json()["decision"] == "approved"
    assert audit_response.status_code == 200
    assert audit_response.json()[0]["details"]["new_status"] == "approved"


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
