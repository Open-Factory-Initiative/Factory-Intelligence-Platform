from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

CURRENT_RUNTIME_DOCS = [
    REPO_ROOT / "DEVELOPMENT_STATUS.md",
    REPO_ROOT / "README.md",
    REPO_ROOT / "FILE_INDEX.md",
    REPO_ROOT / "apps" / "web" / "README.md",
    REPO_ROOT / "services" / "api" / "README.md",
    REPO_ROOT / "services" / "ingestion" / "README.md",
    REPO_ROOT / "services" / "process-sentinel" / "README.md",
    REPO_ROOT / "services" / "simulator" / "README.md",
    REPO_ROOT / "docs" / "ARCHITECTURE.md",
    REPO_ROOT / "docs" / "CONNECTOR_SAFETY_MODEL.md",
    REPO_ROOT / "docs" / "DEMO_RUNBOOK.md",
    REPO_ROOT / "docs" / "DEVELOPMENT.md",
    REPO_ROOT / "docs" / "MVP_SCOPE.md",
    REPO_ROOT / "docs" / "SECURITY_MODEL.md",
    REPO_ROOT / "docs" / "START_HERE_FOR_CODEX.md",
    REPO_ROOT / "docs" / "runtime" / "DOCKER_COMPOSE.md",
    REPO_ROOT / "docs" / "runtime" / "TROUBLESHOOTING.md",
    REPO_ROOT / "prompts" / "03-synthetic-factory-simulator.md",
    REPO_ROOT / "docs" / "demo" / "DEMO_SAFE_COPY_GUIDELINES.md",
    REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_RUNBOOK.md",
    REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_USER_JOURNEY.md",
    REPO_ROOT / "docs" / "demo" / "OPC_UA_DEMO_NAMESPACE.md",
    REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md",
    REPO_ROOT / "docs" / "demo" / "OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md",
    REPO_ROOT / "docs" / "demo" / "PRE_DEMO_CHECKLIST.md",
    REPO_ROOT / "docs" / "demo" / "TROUBLESHOOTING.md",
]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _combined() -> str:
    return "\n".join(_read(path) for path in CURRENT_RUNTIME_DOCS)


def test_current_docs_describe_docker_demo_factory_runtime() -> None:
    content = _combined()

    required_terms = [
        "Demo-Factory protocols",
        "read-only connector worker",
        "FactoryEvent",
        "Process Sentinel",
        "FastAPI API",
        "Next.js Workbench",
        "docker compose -f infra/docker/docker-compose.yml up --build",
    ]

    for term in required_terms:
        assert term in content


def test_current_docs_do_not_present_in_repo_generation_as_default_path() -> None:
    forbidden_terms = [
        "Run the simulator-backed Process Sentinel flow",
        "simulator-backed demo data",
        "make demo-data",
        "make demo-ingest",
        "make demo-sentinel-run",
        "make simulate SCENARIO=gradual_drift",
        "Synthetic Factory Simulator\n",
        "simulator-first",
        "is being introduced through epic #232",
        "is being built across epic #232",
        "is being built across the Dockerized runtime epic",
        "moving toward the Docker/Demo-Factory runtime direction",
        "FIP is moving toward this Docker/Demo-Factory runtime path",
        "Compose services are still landing",
        "`apps/web` is a placeholder",
        "the Next.js workbench has not been implemented",
        "default local MVP flow still uses JSONL storage",
        "make test-e2e` should print the placeholder message",
    ]

    for path in CURRENT_RUNTIME_DOCS:
        content = _read(path)
        for term in forbidden_terms:
            assert term not in content, f"{term!r} should not appear in {path}"


def test_runtime_docs_preserve_read_only_safety_boundary() -> None:
    content = _combined()

    required_terms = [
        "read-only",
        "industrial writeback",
        "arbitrary tag writes",
        "product disposition",
        "QMS/MES writeback",
        "production readiness",
    ]

    for term in required_terms:
        assert term in content


def test_development_status_describes_completed_compose_runtime() -> None:
    status = _read(REPO_ROOT / "DEVELOPMENT_STATUS.md")

    required_terms = [
        "Last reviewed: 2026-05-27",
        "`postgres`, `api`, `web`",
        "`connector-worker`",
        "`sentinel-worker`",
        "Demo-Factory runs separately",
        "FACTORY_STORAGE_BACKEND=postgres",
        "make compose-smoke",
        "Next.js Workbench renders",
        "docs/runtime/DOCKER_COMPOSE.md",
        "docs/runtime/TROUBLESHOOTING.md",
    ]

    for term in required_terms:
        assert term in status


def test_learning_log_documents_runtime_direction_without_rewriting_history() -> None:
    learning_log = _read(REPO_ROOT / "docs" / "LEARNING_LOG.md")

    assert "## 2026-05-26 - Runtime documentation direction cleanup" in learning_log
    assert "external Demo-Factory protocol data" in learning_log
    assert "Historical entries were preserved" in learning_log
