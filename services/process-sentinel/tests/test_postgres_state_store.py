from __future__ import annotations

import os
from pathlib import Path

import pytest
from factory_ingestion.storage import PostgresEventStore, event_store_from_config
from factory_simulator import generate_events
from process_sentinel import run_sentinel
from process_sentinel.storage import (
    InvalidRecommendationTransitionError,
    PostgresSentinelStateStore,
    SentinelStateStore,
    sentinel_store_from_config,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_SQL = REPO_ROOT / "services" / "ingestion" / "schema.sql"
TEST_DATABASE_URL = os.getenv("FACTORY_TEST_DATABASE_URL")


def test_sentinel_store_from_config_keeps_jsonl_default(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("FACTORY_STORAGE_BACKEND", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    store = sentinel_store_from_config(state_dir=tmp_path / "sentinel")

    assert isinstance(store, SentinelStateStore)


def test_sentinel_store_from_config_requires_database_url_for_postgres(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="DATABASE_URL is required"):
        sentinel_store_from_config(storage_backend="postgres")


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set FACTORY_TEST_DATABASE_URL to run Postgres Sentinel state integration tests",
)
def test_postgres_sentinel_state_persists_run_result_decision_and_audit() -> None:
    _reset_database(TEST_DATABASE_URL)
    store = PostgresSentinelStateStore(TEST_DATABASE_URL)
    result = run_sentinel(generate_events("fill_weight_drift_demo", seed=120, count=30))
    recommendation = result.recommendations[0]

    store.save_run_result(result)
    approval = store.record_decision(
        recommendation_id=recommendation.recommendation_id,
        decision="approved",
        reviewer="quality_engineer",
        reason="Evidence supports containment review.",
    )

    assert store.get_detection("det_fill_weight_gradual_drift") == result.detections[0]
    assert store.list_evidence("det_fill_weight_gradual_drift") == result.evidence_items
    updated = store.get_recommendation(recommendation.recommendation_id)
    assert updated is not None
    assert updated.status == "approved"
    assert store.list_recommendations(status="needs_review") == []
    assert [item.recommendation_id for item in store.list_recommendations(status="approved")] == [
        recommendation.recommendation_id
    ]
    assert store.list_approval_decisions(recommendation.recommendation_id) == [approval]
    audit_events = store.list_audit_events(recommendation.recommendation_id)
    assert len(audit_events) == 1
    assert audit_events[0].details == {
        "reason": "Evidence supports containment review.",
        "previous_status": "needs_review",
        "new_status": "approved",
    }
    assert store.build_rca_capa_draft("det_fill_weight_gradual_drift") is not None

    with pytest.raises(InvalidRecommendationTransitionError, match="already approved"):
        store.record_decision(
            recommendation_id=recommendation.recommendation_id,
            decision="deferred",
            reviewer="quality_manager",
            reason="Second decision should be blocked.",
        )


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="set FACTORY_TEST_DATABASE_URL to run Postgres Sentinel state integration tests",
)
def test_process_sentinel_reads_events_from_postgres_and_writes_state() -> None:
    _reset_database(TEST_DATABASE_URL)
    source_events = generate_events("fill_weight_drift_demo", seed=120, count=30)
    postgres_events = PostgresEventStore(TEST_DATABASE_URL)
    for event in source_events:
        postgres_events.append(event)

    events = event_store_from_config(
        database_url=TEST_DATABASE_URL,
        storage_backend="postgres",
    ).list_events()
    result = run_sentinel(events)
    store = sentinel_store_from_config(
        database_url=TEST_DATABASE_URL,
        storage_backend="postgres",
    )
    store.save_run_result(result)

    assert events == source_events
    assert store.get_detection("det_fill_weight_gradual_drift") is not None
    assert store.list_recommendations(status="needs_review")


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
