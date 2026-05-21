from __future__ import annotations

import pytest
from factory_simulator import generate_events
from process_sentinel import run_sentinel
from process_sentinel.storage import (
    InvalidRecommendationTransitionError,
    SentinelStateStore,
)


def seed_store(tmp_path):
    result = run_sentinel(generate_events("fill_weight_drift_demo", seed=120, count=30))
    store = SentinelStateStore(tmp_path)
    store.save_run_result(result)
    recommendation = result.recommendations[0]
    return store, recommendation


def test_governed_recommendation_decision_updates_status_and_writes_audit(tmp_path) -> None:
    store, recommendation = seed_store(tmp_path)

    approval = store.record_decision(
        recommendation_id=recommendation.recommendation_id,
        decision="approved",
        reviewer="quality_engineer",
        reason="Evidence supports containment review.",
    )
    updated = store.get_recommendation(recommendation.recommendation_id)
    approvals = store.list_approval_decisions(recommendation.recommendation_id)
    audit_events = store.list_audit_events(recommendation.recommendation_id)

    assert updated is not None
    assert recommendation.status == "needs_review"
    assert updated.status == "approved"
    assert approval.decision == "approved"
    assert approvals == [approval]
    assert len(audit_events) == 1
    assert audit_events[0].actor == "quality_engineer"
    assert audit_events[0].action == "recommendation.approved"
    assert audit_events[0].entity_type == "recommendation"
    assert audit_events[0].entity_id == recommendation.recommendation_id
    assert audit_events[0].details == {
        "reason": "Evidence supports containment review.",
        "previous_status": "needs_review",
        "new_status": "approved",
    }


def test_governed_recommendation_cannot_be_decided_twice(tmp_path) -> None:
    store, recommendation = seed_store(tmp_path)

    store.record_decision(
        recommendation_id=recommendation.recommendation_id,
        decision="deferred",
        reviewer="quality_engineer",
        reason="Needs more process review.",
    )

    with pytest.raises(InvalidRecommendationTransitionError, match="already deferred"):
        store.record_decision(
            recommendation_id=recommendation.recommendation_id,
            decision="approved",
            reviewer="quality_manager",
            reason="Second decision should be blocked.",
        )

    assert len(store.list_approval_decisions(recommendation.recommendation_id)) == 1
    assert len(store.list_audit_events(recommendation.recommendation_id)) == 1


def test_recommendations_can_be_filtered_by_lifecycle_status(tmp_path) -> None:
    store, recommendation = seed_store(tmp_path)

    assert store.list_recommendations(status="needs_review") == [recommendation]
    assert store.list_recommendations(status="approved") == []

    store.record_decision(
        recommendation_id=recommendation.recommendation_id,
        decision="approved",
        reviewer="quality_engineer",
        reason="Evidence supports approval.",
    )

    assert store.list_recommendations(status="needs_review") == []
    assert [item.recommendation_id for item in store.list_recommendations(status="approved")] == [
        recommendation.recommendation_id
    ]
