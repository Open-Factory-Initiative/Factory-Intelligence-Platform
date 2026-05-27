from __future__ import annotations

from pathlib import Path

import pytest
from factory_api.compose_smoke import (
    ComposeSmokeConfig,
    ComposeSmokeError,
    _connector_emitted_events,
    _healthy_runtime_metadata,
    _non_empty_events,
    _parse_services,
    _rendered_workbench,
    build_compose_environment,
    run_smoke,
)


def test_compose_smoke_environment_points_at_demo_factory_fixtures() -> None:
    config = ComposeSmokeConfig()

    env = build_compose_environment(config)

    assert env["FACTORY_CONNECTION_PROFILES_STORE"].endswith(
        "/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json"
    )
    assert env["CONNECTOR_POLL_INTERVAL_SECONDS"] == "5"
    assert env["SENTINEL_RUN_INTERVAL_SECONDS"] == "5"
    assert env["FACTORY_SOURCE_MODE"] == "external_demo_factory"
    assert env["FACTORY_CONNECTOR_MODE"] == "read_only"
    assert env["FIP_API_PORT"] == "18000"
    assert env["FIP_WEB_PORT"] == "13000"
    assert env["FIP_PUBLIC_API_URL"] == "http://localhost:18000"


def test_health_validation_requires_runtime_metadata() -> None:
    health = _healthy_runtime_metadata(
        {
            "status": "ok",
            "source_mode": "external_demo_factory",
            "storage_backend": "postgres",
            "connector_mode": "read_only",
        }
    )

    assert health is not None
    assert health["storage_backend"] == "postgres"

    with pytest.raises(ComposeSmokeError, match="missing fields"):
        _healthy_runtime_metadata({"status": "ok"})


def test_compose_smoke_accepts_readable_no_detection_state() -> None:
    commands: list[tuple[str, ...]] = []

    def runner(args, _env):
        commands.append(tuple(args))
        if args[-1] == "--services":
            return "\n".join(
                ["postgres", "api", "web", "connector-worker", "sentinel-worker"]
            )
        if args[-1] == "ps":
            return "NAME SERVICE STATUS\nfip-api api running\n"
        if "logs" in args:
            return "connector worker poll complete: poll_index=0 emitted_events=1 errors=0"
        return ""

    def get_json(url: str):
        if url.endswith("/health"):
            return {
                "status": "ok",
                "source_mode": "external_demo_factory",
                "storage_backend": "postgres",
                "connector_mode": "read_only",
            }
        if url.endswith("/events"):
            return [{"event_id": "evt_1"}]
        if url.endswith("/sentinel/detections"):
            return []
        raise AssertionError(f"unexpected URL: {url}")

    result = run_smoke(
        ComposeSmokeConfig(compose_file=Path("compose.yml"), start_stack=False),
        command_runner=runner,
        get_json=get_json,
        get_text=lambda _url: (200, "<html>Factory Intelligence Platform</html>"),
    )

    assert result.event_count == 1
    assert result.detection_count == 0
    assert ("docker", "compose", "-f", "compose.yml", "ps", "--services") in commands


def test_compose_smoke_treats_empty_events_as_missing_source_state() -> None:
    assert _non_empty_events([]) is None


def test_parse_services_and_workbench_render_checks_are_tolerant() -> None:
    assert _parse_services("api\n\nweb\n") == ["api", "web"]
    assert _rendered_workbench((200, "<html>Factory Intelligence Platform</html>")) is not None
    assert _rendered_workbench((503, "starting")) is None
    assert _connector_emitted_events("emitted_events=0\nemitted_events=2") == (
        "emitted_events=2"
    )
    assert _connector_emitted_events("emitted_events=0") is None
