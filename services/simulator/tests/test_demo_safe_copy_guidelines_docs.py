from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
GUIDELINES = REPO_ROOT / "docs" / "demo" / "DEMO_SAFE_COPY_GUIDELINES.md"
GOVERNED_ACTIONS = REPO_ROOT / "docs" / "GOVERNED_ACTIONS.md"
MANUFACTURER_RUNBOOK = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_RUNBOOK.md"
OPERATIONS_RUNBOOK = REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md"
JOURNEY = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_USER_JOURNEY.md"
IA_DOC = REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md"
WEB_APP = REPO_ROOT / "apps" / "web" / "app"


def _content() -> str:
    return GUIDELINES.read_text(encoding="utf-8")


def test_demo_safe_copy_guidelines_exist_and_are_linked() -> None:
    assert GUIDELINES.exists()

    doc_path = "docs/demo/DEMO_SAFE_COPY_GUIDELINES.md"
    linked_docs = [
        GOVERNED_ACTIONS,
        MANUFACTURER_RUNBOOK,
        OPERATIONS_RUNBOOK,
        JOURNEY,
        IA_DOC,
    ]

    for linked_doc in linked_docs:
        assert doc_path in linked_doc.read_text(encoding="utf-8")


def test_demo_safe_copy_guidelines_define_approved_terms() -> None:
    content = _content()

    approved_terms = [
        "simulator-backed demo data",
        "local demo state",
        "advisory Process Sentinel finding",
        "drift detection",
        "detection",
        "finding",
        "evidence timeline",
        "simulator-backed evidence",
        "traceable demo events",
        "advisory recommendation",
        "governed recommendation",
        "evidence-backed recommendation",
        "human-reviewed decision support",
        "named human reviewer",
        "local demo audit feedback",
        "local demo audit trail",
        "RCA/CAPA draft preview",
        "draft investigation language",
        "future site validation work would be required before production use",
    ]

    for term in approved_terms:
        assert term in content


def test_demo_safe_copy_guidelines_define_claims_to_avoid() -> None:
    content = _content()

    avoided_claims = [
        "production-ready",
        "validated",
        "GxP-ready",
        "electronic signature",
        "root cause found",
        "caused by",
        "autonomous action",
        "QMS/MES submission",
        "QMS/MES writeback",
        "real plant integration",
        "CAPA created",
        "LLM-generated decision",
    ]

    for claim in avoided_claims:
        assert claim in content


def test_demo_safe_copy_guidelines_include_sample_microcopy_for_workbench_states() -> None:
    content = _content()

    required_sections = [
        "### Overview",
        "### Detection Detail",
        "### Evidence Timeline",
        "### Recommendation Review",
        "### Decision Feedback",
        "### RCA/CAPA Draft",
        "### Empty States",
        "### API Errors",
        "API connection issue",
        "The Workbench could not reach the local simulator-backed API.",
    ]

    for section in required_sections:
        assert section in content


def test_current_workbench_copy_keeps_demo_safe_terms_visible() -> None:
    app_files = [
        WEB_APP / "components" / "demo-state.tsx",
        WEB_APP / "page.tsx",
        WEB_APP / "detections" / "[detectionId]" / "page.tsx",
        WEB_APP / "recommendations" / "page.tsx",
        WEB_APP / "recommendations" / "recommendation-review-panel.tsx",
        WEB_APP / "rca-capa-draft" / "page.tsx",
    ]
    app_copy = "\n".join(path.read_text(encoding="utf-8") for path in app_files)

    required_safe_copy = [
        "Simulator-backed demo data",
        "API connection issue",
        "Why this was flagged",
        "Simulator-backed evidence",
        "Recommendations are advisory decision support",
        "Demo audit feedback",
        "validated production audit record or electronic signature",
        "not automatically submitted to QMS or MES",
    ]
    forbidden_overclaims = [
        "root cause found",
        "production-ready",
        "GxP-ready",
        "QMS/MES submission",
        "CAPA created",
        "real plant integration",
    ]

    for phrase in required_safe_copy:
        assert phrase in app_copy
    for phrase in forbidden_overclaims:
        assert phrase not in app_copy
