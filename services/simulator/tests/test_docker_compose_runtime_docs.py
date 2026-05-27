from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
README = REPO_ROOT / "README.md"
DOCKER_COMPOSE_DOC = REPO_ROOT / "docs" / "runtime" / "DOCKER_COMPOSE.md"
TROUBLESHOOTING_DOC = REPO_ROOT / "docs" / "runtime" / "TROUBLESHOOTING.md"
DOCKER_COMPOSE_FILE = REPO_ROOT / "infra" / "docker" / "docker-compose.yml"

LINKING_DOCS = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs" / "DEMO_RUNBOOK.md",
    REPO_ROOT / "docs" / "DEVELOPMENT.md",
    REPO_ROOT / "docs" / "TESTING.md",
    REPO_ROOT / "apps" / "web" / "README.md",
    REPO_ROOT / "services" / "api" / "README.md",
    REPO_ROOT / "services" / "ingestion" / "README.md",
    REPO_ROOT / "services" / "process-sentinel" / "README.md",
    REPO_ROOT / "services" / "simulator" / "README.md",
]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_docker_compose_runtime_doc_includes_required_commands() -> None:
    content = _read(DOCKER_COMPOSE_DOC)
    readme = _read(README)

    required_commands = [
        "cd ../Demo-Factory",
        "docker compose up -d --build",
        "cd ../Factory-Intelligence-Platform",
        "docker compose -f infra/docker/docker-compose.yml up --build",
        "docker compose -f infra/docker/docker-compose.yml ps",
        "docker compose -f infra/docker/docker-compose.yml logs -f",
        "curl http://localhost:8000/health",
        "docker compose -f infra/docker/docker-compose.yml down",
        "docker compose -f infra/docker/docker-compose.yml down -v",
        "docker compose -f infra/docker/docker-compose.yml config",
        "make compose-smoke",
    ]

    for command in required_commands:
        assert command in content

    for command in [
        "docker compose -f infra/docker/docker-compose.yml up --build",
        "docker compose -f infra/docker/docker-compose.yml ps",
        "docker compose -f infra/docker/docker-compose.yml logs -f",
        "curl http://localhost:8000/health",
        "docker compose -f infra/docker/docker-compose.yml down",
        "docker compose -f infra/docker/docker-compose.yml down -v",
        "make compose-smoke",
    ]:
        assert command in readme


def test_docker_compose_runtime_doc_covers_urls_and_dependency_order() -> None:
    content = _read(DOCKER_COMPOSE_DOC)

    required_terms = [
        "Start Demo-Factory first",
        "Demo-Factory is a local development source fixture",
        "http://localhost:8000/health",
        "http://localhost:8000/docs",
        "http://localhost:3000",
        "http://localhost:3000/protocol-diagnostics",
        "http://localhost:8000/connection-profiles",
        "POST http://localhost:8000/connection-profiles/{profile_id}/test",
    ]

    for term in required_terms:
        assert term in content


def test_docker_compose_runtime_defaults_to_postgres_storage() -> None:
    compose = _read(DOCKER_COMPOSE_FILE)
    runtime_doc = _read(DOCKER_COMPOSE_DOC)

    required_terms = [
        "FACTORY_STORAGE_BACKEND: postgres",
        "DATABASE_URL: postgresql://postgres:postgres@postgres:5432/factory_intelligence",
    ]

    for term in required_terms:
        assert term in compose
        assert term.replace(": ", "=") in runtime_doc


def test_docker_compose_runtime_defines_fip_services_without_simulator() -> None:
    compose = _read(DOCKER_COMPOSE_FILE)
    runtime_doc = _read(DOCKER_COMPOSE_DOC)

    required_compose_terms = [
        "python-runtime.Dockerfile",
        "apps/web",
        "api:",
        "web:",
        "connector-worker:",
        "sentinel-worker:",
        "NEXT_PUBLIC_API_BASE_URL",
        "${FIP_API_PORT:-8000}:8000",
        "${FIP_WEB_PORT:-3000}:3000",
        "FIP_PUBLIC_API_URL",
        "FIP_API_URL: http://api:8000",
        "http://localhost:8000",
        "http://api:8000",
        "FACTORY_CONNECTION_PROFILES_STORE",
        "DEMO_FACTORY_HOST",
        "DEMO_FACTORY_OPCUA_ENDPOINT",
        "DEMO_FACTORY_MQTT_ENDPOINT",
        "DEMO_FACTORY_BACNET_ENDPOINT",
        "freeopcua/server/",
        "CONNECTOR_POLL_INTERVAL_SECONDS",
        "CONNECTOR_INTERVAL_SECONDS",
        "SENTINEL_RUN_INTERVAL_SECONDS",
        "SENTINEL_INTERVAL_SECONDS",
        "healthcheck:",
    ]

    for term in required_compose_terms:
        assert term in compose

    assert "opcua-simulator:" not in compose
    assert "infra/docker/opcua-simulator.Dockerfile" not in compose

    for service in [
        "`postgres`",
        "`api`",
        "`web`",
        "`connector-worker`",
        "`sentinel-worker`",
    ]:
        assert service in runtime_doc
    assert "It does not start an in-repo simulator service." in runtime_doc
    assert "server-rendered\nNext.js requests" in runtime_doc
    assert "`web` container use `FIP_API_URL`" in runtime_doc
    assert "`http://localhost:8000` points\nback at the `web` container" in runtime_doc


def test_makefile_includes_compose_wrappers() -> None:
    makefile = _read(REPO_ROOT / "Makefile")
    readme = _read(README)

    for target in [
        "compose-up:",
        "compose-down:",
        "compose-ps:",
        "compose-logs:",
        "compose-config:",
        "compose-smoke:",
    ]:
        assert target in makefile

    for command in [
        "make compose-up",
        "make compose-ps",
        "make compose-logs",
        "make compose-config",
        "make compose-down",
        "make compose-smoke",
    ]:
        assert command in readme or command in _read(DOCKER_COMPOSE_DOC)


def test_compose_smoke_docs_describe_runtime_checks() -> None:
    content = _read(DOCKER_COMPOSE_DOC) + "\n" + _read(REPO_ROOT / "docs" / "TESTING.md")
    makefile = _read(REPO_ROOT / "Makefile")

    required_terms = [
        "make compose-smoke",
        "Demo-Factory already running separately",
        "`GET http://localhost:18000/health` returns healthy runtime metadata",
        "ports `18000` for the FIP API and `13000`",
        "Connector ingestion has produced FactoryEvents",
        "Process Sentinel detection state is readable",
        "The Workbench renders at `http://localhost:3000`",
        "missing-source guidance",
        "docker compose -f infra/docker/docker-compose.yml logs --tail=100 connector-worker",
    ]

    for term in required_terms:
        assert term in content

    assert "$(PYTHON) -m factory_api.compose_smoke" in makefile


def test_runtime_troubleshooting_covers_expected_failure_modes() -> None:
    content = _read(TROUBLESHOOTING_DOC)

    required_sections = [
        "Docker Daemon Is Not Running",
        "Demo-Factory Is Not Running",
        "Port Conflict",
        "Postgres Fails Health Checks",
        "Connector Worker Cannot Reach Sources",
        "API Is Not Healthy",
        "Workbench Is Not Loading",
    ]

    for section in required_sections:
        assert section in content

    for command in [
        "docker version",
        "docker compose -f infra/docker/docker-compose.yml config",
        "docker compose -f infra/docker/docker-compose.yml logs -f postgres",
        "curl http://localhost:8000/health",
        "curl -X POST http://localhost:8000/connection-profiles/{profile_id}/test",
    ]:
        assert command in content


def test_runtime_docs_linked_from_required_entry_points() -> None:
    for path in LINKING_DOCS:
        content = _read(path)
        assert "docs/runtime/DOCKER_COMPOSE.md" in content, str(path)
        assert "docs/runtime/TROUBLESHOOTING.md" in content, str(path)


def test_runtime_docs_preserve_read_only_safety_boundary() -> None:
    content = _read(DOCKER_COMPOSE_DOC) + "\n" + _read(TROUBLESHOOTING_DOC)

    required_terms = [
        "read-only",
        "industrial writeback",
        "arbitrary tag writes",
        "MQTT command publishing",
        "BACnet writes",
        "product disposition",
        "QMS/MES",
        "not production validation evidence",
    ]

    for term in required_terms:
        assert term in content
