from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
IA_DOC = REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md"
JOURNEY = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_USER_JOURNEY.md"
OPERATIONS_RUNBOOK = REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md"
APP_LAYOUT = REPO_ROOT / "apps" / "web" / "app" / "layout.tsx"
E2E_SPEC = REPO_ROOT / "apps" / "web" / "e2e" / "operations-workbench-demo.spec.ts"


def _content() -> str:
    return IA_DOC.read_text(encoding="utf-8")


def test_operations_workbench_ia_doc_exists_and_is_linked() -> None:
    assert IA_DOC.exists()

    doc_path = "docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md"
    assert doc_path in JOURNEY.read_text(encoding="utf-8")
    assert doc_path in OPERATIONS_RUNBOOK.read_text(encoding="utf-8")


def test_operations_workbench_ia_matches_current_route_map() -> None:
    content = _content()
    layout = APP_LAYOUT.read_text(encoding="utf-8")
    e2e_spec = E2E_SPEC.read_text(encoding="utf-8")

    required_routes = [
        "`/`",
        "`/detections`",
        "`/detections/{detection_id}`",
        "`/recommendations`",
        "`/recommendations?detection_id={detection_id}`",
        "`/rca-capa-draft`",
        "`/rca-capa-draft?detection_id={detection_id}`",
        "`docs/demo/*.md`",
    ]
    nav_labels = ["Overview", "Detections", "Recommendations", "RCA/CAPA Draft"]

    for route in required_routes:
        assert route in content
    for label in nav_labels:
        assert label in content
        assert label in layout
    assert "Evidence timeline" in e2e_spec
    assert "Recommendation review" in e2e_spec


def test_operations_workbench_ia_covers_required_pages_and_states() -> None:
    content = _content()

    required_terms = [
        "Overview",
        "Detections",
        "Detection Detail",
        "Evidence Timeline",
        "Recommendations",
        "Recommendation Review",
        "RCA/CAPA Draft",
        "Demo Runbook/Help",
        "Purpose",
        "Primary Action",
        "Secondary Actions",
        "Required API/Data",
        "Empty State",
        "Loading State",
        "Error State",
        "Demo Copy",
        "Accessibility Considerations",
    ]

    for term in required_terms:
        assert term in content


def test_operations_workbench_ia_records_embedded_evidence_and_docs_only_help() -> None:
    content = _content()

    required_terms = [
        "Evidence Timeline stays embedded in Detection Detail",
        "should not become a separate route yet",
        "Demo Runbook/Help remains documentation-only",
        "An in-app help panel would add navigation",
        "The current Workbench API client is sufficient for this IA",
        "create a follow-up issue",
    ]

    for term in required_terms:
        assert term in content


def test_operations_workbench_ia_rejects_non_demo_critical_scope() -> None:
    content = _content()

    rejected_scope = [
        "Production enterprise IA",
        "Multi-site administration",
        "Auth/RBAC",
        "Connector or integration configuration",
        "Global search",
        "Mobile app IA",
        "Model gateway",
        "RAG",
        "AI governance screens",
        "Production validation",
        "Direct industrial writeback",
        "CAPA creation",
    ]

    for term in rejected_scope:
        assert term in content
