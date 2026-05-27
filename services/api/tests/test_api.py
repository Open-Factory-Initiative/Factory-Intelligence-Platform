from __future__ import annotations

from pathlib import Path

from factory_api.main import create_app
from factory_ingestion.storage import JsonlEventStore
from factory_simulator import generate_events
from fastapi.testclient import TestClient
from process_sentinel import SentinelStateStore, run_sentinel


def seed_state(tmp_path: Path) -> tuple[Path, Path]:
    events_store_path = tmp_path / "events.jsonl"
    state_dir = tmp_path / "sentinel"
    events = generate_events("fill_weight_drift_demo", seed=120, count=30)
    event_store = JsonlEventStore(events_store_path)
    for event in events:
        event_store.append(event)
    SentinelStateStore(state_dir).save_run_result(run_sentinel(events))
    return events_store_path, state_dir


def test_health_endpoint(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/health")

    assert response.status_code == 200
    health = response.json()
    assert health["status"] == "ok"
    assert health["source_mode"] == "external_demo_factory"
    assert health["storage_backend"] == "jsonl"
    assert health["connector_mode"] == "read_only"
    assert health["simulator_backed"] is False
    assert "Deprecated compatibility field" in health["simulator_backed_migration_note"]


def test_context_question_endpoint_answers_supported_detection_question(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.post(
        "/context/questions",
        json={"question": "What is the most important finding right now?"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["question"] == "What is the most important finding right now?"
    assert body["confidence"] == "supported"
    assert "highest-priority finding" in body["answer"]
    assert "det_fill_weight_gradual_drift" in body["answer"]
    assert body["sources"] == [
        {
            "type": "detection",
            "id": "det_fill_weight_gradual_drift",
            "label": (
                "Advisory: fill weight is trending upward, which may move the affected "
                "work order toward the upper quality limit."
            ),
            "href": "/detections/det_fill_weight_gradual_drift",
        }
    ]


def test_context_question_endpoint_uses_evidence_for_why_question(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.post(
        "/context/questions",
        json={"question": "Why was the primary detection flagged?"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["confidence"] == "supported"
    assert "was flagged because" in body["answer"]
    assert "Baseline average" in body["answer"]
    assert [source["type"] for source in body["sources"]] == [
        "detection",
        "evidence",
        "evidence",
    ]
    assert body["sources"][1]["href"] == "/detections/det_fill_weight_gradual_drift"


def test_context_question_endpoint_returns_partial_context_when_field_missing(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.post(
        "/context/questions",
        json={"question": "What is the current batch and shift supervisor?"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["confidence"] == "partial"
    assert "BATCH-DEMO-1007" in body["answer"]
    assert "shift assignment" in body["answer"]
    assert {source["type"] for source in body["sources"]} >= {
        "site",
        "area",
        "asset",
        "batch",
        "work_order",
    }


def test_context_question_endpoint_answers_recommendation_and_health_questions(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    recommendation_response = client.post(
        "/context/questions",
        json={"question": "How many recommendations are pending review?"},
    )
    health_response = client.post(
        "/context/questions",
        json={"question": "What is the API and source health?"},
    )

    recommendation = recommendation_response.json()
    health = health_response.json()
    assert recommendation_response.status_code == 200
    assert recommendation["confidence"] == "supported"
    assert "1 pending governed recommendations" in recommendation["answer"]
    assert recommendation["sources"][0]["type"] == "recommendation"
    assert recommendation["sources"][0]["href"] == (
        "/recommendations?detection_id=det_fill_weight_gradual_drift"
    )
    assert health_response.status_code == 200
    assert health["confidence"] == "supported"
    assert "external_demo_factory source mode" in health["answer"]
    assert [source["href"] for source in health["sources"]] == [
        "/protocol-diagnostics",
        "/connections",
    ]


def test_context_question_endpoint_fails_safely_for_unsupported_question(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.post(
        "/context/questions",
        json={"question": "Write a CAPA and close the deviation automatically."},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["confidence"] == "unsupported"
    assert "deterministic questions" in body["answer"]
    assert body["sources"] == []
    assert "What is the most important finding right now?" in body["suggested_questions"]


def test_context_question_endpoint_rejects_empty_question(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.post("/context/questions", json={"question": "   "})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_failed"


def test_event_and_detection_query_endpoints(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    events_response = client.get("/events?event_type=process.measurement.recorded")
    detections_response = client.get("/sentinel/detections")

    assert events_response.status_code == 200
    assert len(events_response.json()) > 0
    assert detections_response.status_code == 200
    assert detections_response.json()[0]["status"] == "recommendation_created"


def test_demo_detection_detail_endpoint_exposes_expected_lookup_fields(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    list_response = client.get("/sentinel/detections")
    detail_response = client.get("/sentinel/detections/det_fill_weight_gradual_drift")

    assert list_response.status_code == 200
    assert detail_response.status_code == 200
    assert [item["detection_id"] for item in list_response.json()] == [
        "det_fill_weight_gradual_drift"
    ]
    assert detail_response.json()["detection_id"] == "det_fill_weight_gradual_drift"
    assert detail_response.json()["summary"] == (
        "Advisory: fill weight is trending upward, which may move the affected "
        "work order toward the upper quality limit."
    )
    assert "root cause" not in detail_response.json()["summary"].lower()
    assert "caused by" not in detail_response.json()["summary"].lower()
    assert detail_response.json()["severity"] == "medium"
    assert detail_response.json()["confidence"] > 0.7
    assert detail_response.json()["related_work_order_id"] == "WO-DEMO-1007"
    assert detail_response.json()["related_asset_ids"] == ["filler_f_201"]


def test_demo_detection_evidence_endpoint_returns_demo_ready_timeline(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/sentinel/detections/det_fill_weight_gradual_drift/evidence")

    evidence = response.json()
    assert response.status_code == 200
    assert len(evidence) == 2
    assert [item["timestamp"] for item in evidence] == sorted(
        item["timestamp"] for item in evidence
    )
    assert [item["evidence_type"] for item in evidence] == [
        "process_signal",
        "quality_result",
    ]
    assert [item["severity"] for item in evidence] == ["medium", "medium"]
    assert all(item["title"] for item in evidence)
    assert all(item["description"] for item in evidence)
    assert all(item["source_event_ids"] for item in evidence)
    assert all(item["related_work_order_ids"] == ["WO-DEMO-1007"] for item in evidence)
    assert all(item["related_batch_ids"] == ["BATCH-DEMO-1007"] for item in evidence)
    assert evidence[0]["related_asset_ids"] == ["filler_f_201"]
    assert evidence[1]["related_asset_ids"] == ["checkweigher_cw_201"]
    assert all(0.0 <= item["score"] <= 1.0 for item in evidence)
    assert "Baseline average" in evidence[0]["description"]
    assert "recent average" in evidence[0]["description"]
    assert "process signal" in evidence[1]["description"]

    linked_event_ids = [source_id for item in evidence for source_id in item["source_event_ids"]]
    linked_events = [client.get(f"/events/{event_id}").json() for event_id in linked_event_ids]

    assert all(event["event_id"] in linked_event_ids for event in linked_events)
    assert {event["context"]["batch_id"] for event in linked_events} == {"BATCH-DEMO-1007"}
    assert {event["context"]["work_order_id"] for event in linked_events} == {"WO-DEMO-1007"}


def test_detection_evidence_endpoint_returns_empty_state_for_detection_without_evidence(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    (state_dir / "evidence.json").write_text("[]\n", encoding="utf-8")
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/sentinel/detections/det_fill_weight_gradual_drift/evidence")

    assert response.status_code == 200
    assert response.json() == []


def test_detection_evidence_endpoint_returns_not_found_for_missing_detection(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/sentinel/detections/det_missing/evidence")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "detection_not_found",
            "message": "Detection not found: det_missing",
        }
    }


def test_domain_model_query_endpoints(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    site_response = client.get("/sites/greenville_demo_site")
    signal_response = client.get("/process-signals/fill_weight")
    quality_response = client.get("/quality-results?batch_id=BATCH-DEMO-1007")
    investigation_response = client.get("/investigations/inv_fill_weight_drift_WO_DEMO_1007")

    assert site_response.status_code == 200
    assert site_response.json()["name"] == "Greenville Demo Site"
    assert signal_response.status_code == 200
    assert signal_response.json()["equipment_id"] == "filler_f_201"
    assert quality_response.status_code == 200
    assert quality_response.json()[0]["batch_id"] == "BATCH-DEMO-1007"
    assert quality_response.json()[0]["related_signal_ids"] == [
        "fill_weight",
        "filler_nozzle_pressure",
    ]
    assert investigation_response.status_code == 200
    assert investigation_response.json()["deviation"]["deviation_id"] == (
        "dev_fill_weight_drift_WO_DEMO_1007"
    )


def test_missing_event_uses_documented_error_shape(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/events/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "event_not_found",
            "message": "Event not found: does-not-exist",
        }
    }


def test_missing_domain_object_uses_documented_error_shape(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    response = client.get("/equipment/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "equipment_not_found",
            "message": "Equipment not found: does-not-exist",
        }
    }


def test_demo_recommendation_endpoints_expose_review_fields(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    list_response = client.get("/recommendations")
    recommendation = list_response.json()[0]
    detail_response = client.get(f"/recommendations/{recommendation['recommendation_id']}")

    assert list_response.status_code == 200
    assert detail_response.status_code == 200
    assert recommendation["recommendation_id"] == "rec_fill_weight_gradual_drift"
    assert recommendation["detection_id"] == "det_fill_weight_gradual_drift"
    assert recommendation["status"] == "needs_review"
    assert recommendation["recommended_action"] == (
        "Inspect filler calibration and increase quality checks for the affected demo work "
        "order."
    )
    assert recommendation["rationale"] == (
        "The trend is moving toward the quality limit before confirmed broad failure."
    )
    assert recommendation["risk_level"] == "medium"
    assert recommendation["requires_approval"] is True
    assert recommendation["evidence_ids"] == [
        "evi_fill_weight_baseline_vs_recent",
        "evi_quality_results_recent_window",
    ]
    assert recommendation["created_at"]
    assert detail_response.json() == recommendation


def test_recommendation_approval_creates_decision_and_updates_status(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    recommendation = client.get("/recommendations").json()[0]

    response = client.post(
        f"/recommendations/{recommendation['recommendation_id']}/approve",
        json={"reviewer": "quality_engineer", "reason": "Evidence supports containment."},
    )
    updated = client.get(f"/recommendations/{recommendation['recommendation_id']}").json()

    assert response.status_code == 200
    assert response.json()["decision"] == "approved"
    assert updated["status"] == "approved"


def test_recommendation_review_actions_return_ui_confirmation_fields(
    tmp_path: Path,
) -> None:
    actions = [
        ("approve", "approved"),
        ("reject", "rejected"),
        ("defer", "deferred"),
    ]

    for action, expected_decision in actions:
        events_store_path, state_dir = seed_state(tmp_path / action)
        client = TestClient(
            create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
        )
        recommendation = client.get("/recommendations").json()[0]

        response = client.post(
            f"/recommendations/{recommendation['recommendation_id']}/{action}",
            json={
                "reviewer": "quality_engineer",
                "reason": f"Demo reviewer chose to {action} the recommendation.",
            },
        )
        decision = response.json()
        updated = client.get(f"/recommendations/{recommendation['recommendation_id']}").json()

        assert response.status_code == 200
        assert decision["recommendation_id"] == recommendation["recommendation_id"]
        assert decision["reviewer"] == "quality_engineer"
        assert decision["decision"] == expected_decision
        assert decision["reason"] == f"Demo reviewer chose to {action} the recommendation."
        assert decision["timestamp"] == decision["created_at"]
        assert updated["status"] == expected_decision


def test_recommendation_lifecycle_exposes_pending_completed_decisions_and_audit(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    recommendation = client.get("/recommendations?status=needs_review").json()[0]

    decision_response = client.post(
        f"/recommendations/{recommendation['recommendation_id']}/approve",
        json={
            "reviewer": "quality_engineer",
            "reason": "Evidence links the recommendation to the drift finding.",
        },
    )
    pending_response = client.get("/recommendations?status=needs_review")
    completed_response = client.get("/recommendations?status=approved")
    decisions_response = client.get(
        f"/recommendations/{recommendation['recommendation_id']}/decisions"
    )
    audit_response = client.get(f"/recommendations/{recommendation['recommendation_id']}/audit")

    assert decision_response.status_code == 200
    assert pending_response.status_code == 200
    assert completed_response.status_code == 200
    assert decisions_response.status_code == 200
    assert audit_response.status_code == 200
    assert pending_response.json() == []
    assert [item["recommendation_id"] for item in completed_response.json()] == [
        recommendation["recommendation_id"]
    ]
    assert decisions_response.json() == [decision_response.json()]
    decision = decisions_response.json()[0]
    assert decision["recommendation_id"] == recommendation["recommendation_id"]
    assert decision["reviewer"] == "quality_engineer"
    assert decision["decision"] == "approved"
    assert decision["reason"] == "Evidence links the recommendation to the drift finding."
    assert decision["timestamp"] == decision["created_at"]
    assert len(audit_response.json()) == 1
    audit_event = audit_response.json()[0]
    assert audit_event["audit_event_id"]
    assert audit_event["timestamp"]
    assert audit_event["actor"] == "quality_engineer"
    assert audit_event["action"] == "recommendation.approved"
    assert audit_event["entity_type"] == "recommendation"
    assert audit_event["entity_id"] == recommendation["recommendation_id"]
    assert audit_event["details"] == {
        "reason": "Evidence links the recommendation to the drift finding.",
        "previous_status": "needs_review",
        "new_status": "approved",
    }


def test_recommendation_decision_and_audit_history_start_empty(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    recommendation = client.get("/recommendations").json()[0]

    decisions_response = client.get(
        f"/recommendations/{recommendation['recommendation_id']}/decisions"
    )
    audit_response = client.get(f"/recommendations/{recommendation['recommendation_id']}/audit")

    assert decisions_response.status_code == 200
    assert audit_response.status_code == 200
    assert decisions_response.json() == []
    assert audit_response.json() == []


def test_recommendation_decision_and_audit_history_return_not_found_for_missing_recommendation(
    tmp_path: Path,
) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )

    decisions_response = client.get("/recommendations/rec_missing/decisions")
    audit_response = client.get("/recommendations/rec_missing/audit")

    expected = {
        "error": {
            "code": "recommendation_not_found",
            "message": "Recommendation not found: rec_missing",
        }
    }
    assert decisions_response.status_code == 404
    assert audit_response.status_code == 404
    assert decisions_response.json() == expected
    assert audit_response.json() == expected


def test_recommendation_terminal_state_blocks_second_decision(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    recommendation = client.get("/recommendations").json()[0]

    first_response = client.post(
        f"/recommendations/{recommendation['recommendation_id']}/defer",
        json={"reviewer": "quality_engineer", "reason": "Needs more review."},
    )
    second_response = client.post(
        f"/recommendations/{recommendation['recommendation_id']}/approve",
        json={"reviewer": "quality_manager", "reason": "Second decision should fail."},
    )
    decisions_response = client.get(
        f"/recommendations/{recommendation['recommendation_id']}/decisions"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "invalid_recommendation_transition"
    assert "already deferred" in second_response.json()["error"]["message"]
    assert len(decisions_response.json()) == 1


def test_local_web_origin_can_post_recommendation_decisions(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    recommendation = client.get("/recommendations").json()[0]
    path = f"/recommendations/{recommendation['recommendation_id']}/approve"

    preflight = client.options(
        path,
        headers={
            "Access-Control-Request-Headers": "content-type",
            "Access-Control-Request-Method": "POST",
            "Origin": "http://127.0.0.1:3000",
        },
    )
    response = client.post(
        path,
        headers={"Origin": "http://127.0.0.1:3000"},
        json={"reviewer": "quality_engineer", "reason": "Browser review can post."},
    )

    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"
    assert response.json()["recommendation_id"] == recommendation["recommendation_id"]


def test_rca_capa_draft_uses_detection_evidence_and_recommendation(tmp_path: Path) -> None:
    events_store_path, state_dir = seed_state(tmp_path)
    client = TestClient(
        create_app(events_store_path=events_store_path, sentinel_state_dir=state_dir)
    )
    detection = client.get("/sentinel/detections").json()[0]
    evidence = client.get(f"/sentinel/detections/{detection['detection_id']}/evidence").json()
    recommendation = client.get("/recommendations").json()[0]

    response = client.get(f"/reports/rca-capa-drafts/{detection['detection_id']}")
    draft = response.json()

    assert response.status_code == 200
    assert draft["detection_id"] == detection["detection_id"]
    assert draft["title"] == f"RCA/CAPA draft for {detection['summary']}"
    assert draft["problem_statement"] == detection["summary"]
    assert draft["evidence_summary"] == [item["description"] for item in evidence]
    assert draft["recommended_containment"] == recommendation["recommended_action"]
    assert "root cause" in draft["capa_placeholder"]
    assert "corrective action" in draft["capa_placeholder"]
    assert "preventive action" in draft["capa_placeholder"]
    assert draft["human_review_required"] is True
