from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
JOURNEY = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_USER_JOURNEY.md"
MANUFACTURER_RUNBOOK = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_RUNBOOK.md"
OPERATIONS_RUNBOOK = REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md"


def _content() -> str:
    return JOURNEY.read_text(encoding="utf-8")


def test_manufacturer_demo_user_journey_exists_and_is_linked() -> None:
    assert JOURNEY.exists()

    journey_path = "docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md"
    assert journey_path in MANUFACTURER_RUNBOOK.read_text(encoding="utf-8")
    assert journey_path in OPERATIONS_RUNBOOK.read_text(encoding="utf-8")


def test_manufacturer_demo_user_journey_covers_required_screens() -> None:
    content = _content()

    required_terms = [
        "Overview dashboard",
        "Detection list",
        "Detection detail",
        "Evidence timeline",
        "Governed recommendation review",
        "Decision feedback",
        "RCA/CAPA draft preview",
        "Manufacturer-facing summary",
    ]

    for term in required_terms:
        assert term in content


def test_manufacturer_demo_user_journey_maps_goal_component_data_risk_and_success() -> None:
    content = _content()

    required_terms = [
        "User Goal",
        "Required Screen or Component",
        "Backend/API Data",
        "UX Copy and Safety Language",
        "Risks or Confusion To Avoid",
        "Demo Success Criteria",
        "AppShell",
        "DemoDataBadge",
        "ApiConnectionBanner",
        "DetectionCard",
        "EvidenceTimeline",
        "RecommendationPanel",
        "DecisionForm",
        "DecisionResultCard",
        "RcaCapaDraftPreview",
        "EmptyState",
        "ErrorState",
        "LoadingState",
    ]

    for term in required_terms:
        assert term in content


def test_manufacturer_demo_user_journey_covers_api_dependencies_and_demo_ids() -> None:
    content = _content()

    required_terms = [
        "GET /health",
        "GET /sites",
        "GET /areas",
        "GET /equipment",
        "GET /batches",
        "GET /sentinel/detections",
        "GET /sentinel/detections/{detection_id}",
        "GET /sentinel/detections/{detection_id}/evidence",
        "GET /recommendations",
        "GET /recommendations/{recommendation_id}",
        "POST /recommendations/{recommendation_id}/approve",
        "POST /recommendations/{recommendation_id}/reject",
        "POST /recommendations/{recommendation_id}/defer",
        "GET /recommendations/{recommendation_id}/decisions",
        "GET /recommendations/{recommendation_id}/audit",
        "GET /reports/rca-capa-drafts/{detection_id}",
        "det_fill_weight_gradual_drift",
        "rec_fill_weight_gradual_drift",
        "WO-DEMO-1007",
        "BATCH-DEMO-1007",
        "filler_f_201",
    ]

    for term in required_terms:
        assert term in content


def test_manufacturer_demo_user_journey_preserves_demo_boundaries() -> None:
    content = _content()

    required_terms = [
        "simulator-backed demo data",
        "advisory Process Sentinel finding",
        "human-reviewed decision support",
        "governed recommendation",
        "local demo audit trail",
        "RCA/CAPA draft preview for human review",
        "Authentication/RBAC",
        "Real plant connectors",
        "Production validation",
        "Local Model Gateway",
        "RAG",
        "SLM/LLM training",
        "model registry",
        "AI agents",
        "Autonomous execution",
        "QMS/MES writeback",
    ]

    for term in required_terms:
        assert term in content
