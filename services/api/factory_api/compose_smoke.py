from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EXPECTED_SERVICES = (
    "postgres",
    "api",
    "web",
    "connector-worker",
    "sentinel-worker",
)
DEFAULT_COMPOSE_FILE = Path("infra/docker/docker-compose.yml")
DEFAULT_API_URL = "http://localhost:18000"
DEFAULT_WEB_URL = "http://localhost:13000"
DEFAULT_TIMEOUT_SECONDS = 120.0
DEFAULT_POLL_INTERVAL_SECONDS = 5.0
DEFAULT_CONNECTION_PROFILE_STORE = (
    "/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json"
)


class ComposeSmokeError(Exception):
    """Raised when the Compose smoke path cannot prove the runtime is healthy."""


@dataclass(frozen=True)
class ComposeSmokeConfig:
    compose_file: Path = DEFAULT_COMPOSE_FILE
    api_url: str = DEFAULT_API_URL
    web_url: str = DEFAULT_WEB_URL
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    poll_interval_seconds: float = DEFAULT_POLL_INTERVAL_SECONDS
    start_stack: bool = True
    build_images: bool = True
    connection_profiles_store: str = DEFAULT_CONNECTION_PROFILE_STORE
    expected_services: tuple[str, ...] = EXPECTED_SERVICES
    environment: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ComposeSmokeResult:
    services: tuple[str, ...]
    health: dict[str, Any]
    event_count: int
    detection_count: int
    web_status: int


CommandRunner = Callable[[Sequence[str], dict[str, str] | None], str]
HttpJsonGetter = Callable[[str], Any]
HttpTextGetter = Callable[[str], tuple[int, str]]


def run_smoke(
    config: ComposeSmokeConfig,
    *,
    command_runner: CommandRunner | None = None,
    get_json: HttpJsonGetter | None = None,
    get_text: HttpTextGetter | None = None,
) -> ComposeSmokeResult:
    runner = command_runner or _run_command
    json_getter = get_json or _get_json
    text_getter = get_text or _get_text
    compose_env = build_compose_environment(config)

    if config.start_stack:
        up_command = _compose_command(config, "up", "-d")
        if config.build_images:
            up_command.append("--build")
        runner(up_command, compose_env)

    ps_output = runner(_compose_command(config, "ps"), compose_env)
    print("FIP Compose services:")
    print(ps_output.strip())

    services = tuple(
        _parse_services(runner(_compose_command(config, "ps", "--services"), compose_env))
    )
    missing_services = sorted(set(config.expected_services) - set(services))
    if missing_services:
        raise ComposeSmokeError(
            "FIP Compose stack is missing expected services: "
            f"{', '.join(missing_services)}.\n"
            "Run: docker compose -f infra/docker/docker-compose.yml ps"
        )

    health = _wait_for(
        description="API health",
        timeout_seconds=config.timeout_seconds,
        poll_interval_seconds=config.poll_interval_seconds,
        probe=lambda: _healthy_runtime_metadata(json_getter(f"{config.api_url}/health")),
    )
    print(
        "API health ok: "
        f"source_mode={health.get('source_mode')} "
        f"storage_backend={health.get('storage_backend')} "
        f"connector_mode={health.get('connector_mode')}"
    )

    events = _wait_for(
        description="connector-ingested events",
        timeout_seconds=config.timeout_seconds,
        poll_interval_seconds=config.poll_interval_seconds,
        probe=lambda: _non_empty_events(json_getter(f"{config.api_url}/events")),
        failure_message=(
            "No FactoryEvents were returned by the composed API. "
            "Start Demo-Factory separately, confirm the connection profile fixture path, "
            "then inspect connector logs:\n"
            "  cd ../Demo-Factory && docker compose ps\n"
            "  docker compose -f infra/docker/docker-compose.yml logs --tail=100 "
            "connector-worker"
        ),
    )
    print(f"Connector ingestion ok: {len(events)} FactoryEvents available.")

    connector_logs = _wait_for(
        description="connector worker emitted-event logs",
        timeout_seconds=config.timeout_seconds,
        poll_interval_seconds=config.poll_interval_seconds,
        probe=lambda: _connector_emitted_events(
            runner(_compose_command(config, "logs", "--tail=200", "connector-worker"), compose_env)
        ),
        failure_message=(
            "The API has FactoryEvents, but connector-worker logs did not show "
            "new emitted events during this smoke run. This can indicate stale "
            "Postgres volume data or an unreachable Demo-Factory source.\n"
            "Recovery:\n"
            "  cd ../Demo-Factory && docker compose ps\n"
            "  docker compose -f infra/docker/docker-compose.yml logs --tail=100 "
            "connector-worker"
        ),
    )
    print(f"Connector worker emitted events in this run: {connector_logs.strip()}")

    detections = _wait_for(
        description="Process Sentinel readable state",
        timeout_seconds=config.timeout_seconds,
        poll_interval_seconds=config.poll_interval_seconds,
        probe=lambda: _readable_collection(json_getter(f"{config.api_url}/sentinel/detections")),
    )
    if detections:
        print(f"Process Sentinel state ok: {len(detections)} detections available.")
    else:
        print(
            "Process Sentinel state readable: no detections yet. "
            "This is acceptable when external-source data has not crossed an advisory rule. "
            "If detections were expected, inspect sentinel-worker logs."
        )

    web_status, _web_body = _wait_for(
        description="Workbench render",
        timeout_seconds=config.timeout_seconds,
        poll_interval_seconds=config.poll_interval_seconds,
        probe=lambda: _rendered_workbench(text_getter(config.web_url)),
    )
    print(f"Workbench render ok: HTTP {web_status} from {config.web_url}.")

    return ComposeSmokeResult(
        services=services,
        health=health,
        event_count=len(events),
        detection_count=len(detections),
        web_status=web_status,
    )


def build_compose_environment(config: ComposeSmokeConfig) -> dict[str, str]:
    env = os.environ.copy()
    env.update(config.environment)
    env.setdefault("FACTORY_CONNECTION_PROFILES_STORE", config.connection_profiles_store)
    env.setdefault("CONNECTOR_POLL_INTERVAL_SECONDS", "5")
    env.setdefault("CONNECTOR_INTERVAL_SECONDS", env["CONNECTOR_POLL_INTERVAL_SECONDS"])
    env.setdefault("SENTINEL_RUN_INTERVAL_SECONDS", "5")
    env.setdefault("SENTINEL_INTERVAL_SECONDS", env["SENTINEL_RUN_INTERVAL_SECONDS"])
    env.setdefault("FACTORY_SOURCE_MODE", "external_demo_factory")
    env.setdefault("FACTORY_CONNECTOR_MODE", "read_only")
    env.setdefault("FIP_API_PORT", _port_from_url(config.api_url))
    env.setdefault("FIP_WEB_PORT", _port_from_url(config.web_url))
    env.setdefault("FIP_PUBLIC_API_URL", config.api_url)
    return env


def parse_config(argv: Sequence[str] | None = None) -> ComposeSmokeConfig:
    parser = argparse.ArgumentParser(
        description=(
            "Smoke test the composed FIP runtime. Start Demo-Factory separately "
            "before running this command."
        )
    )
    parser.add_argument("--compose-file", type=Path, default=DEFAULT_COMPOSE_FILE)
    parser.add_argument("--api-url", default=DEFAULT_API_URL)
    parser.add_argument("--web-url", default=DEFAULT_WEB_URL)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--poll-interval", type=float, default=DEFAULT_POLL_INTERVAL_SECONDS)
    parser.add_argument(
        "--connection-profiles-store",
        default=DEFAULT_CONNECTION_PROFILE_STORE,
        help="Path visible inside FIP containers for Demo-Factory connection fixtures.",
    )
    parser.add_argument(
        "--no-start",
        action="store_true",
        help="Verify an already-running FIP Compose stack instead of starting it.",
    )
    parser.add_argument(
        "--no-build",
        action="store_true",
        help="Start the Compose stack without rebuilding images.",
    )
    args = parser.parse_args(argv)

    return ComposeSmokeConfig(
        compose_file=args.compose_file,
        api_url=args.api_url.rstrip("/"),
        web_url=args.web_url.rstrip("/"),
        timeout_seconds=args.timeout,
        poll_interval_seconds=args.poll_interval,
        start_stack=not args.no_start,
        build_images=not args.no_build,
        connection_profiles_store=args.connection_profiles_store,
    )


def main(argv: Sequence[str] | None = None) -> int:
    config = parse_config(argv)
    try:
        result = run_smoke(config)
    except ComposeSmokeError as exc:
        print(f"compose smoke failed: {exc}", file=sys.stderr)
        _print_failure_diagnostics(config)
        return 1
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"compose smoke failed while running a local command: {exc}", file=sys.stderr)
        _print_failure_diagnostics(config)
        return 1

    print(
        "compose smoke passed: "
        f"services={len(result.services)} events={result.event_count} "
        f"detections={result.detection_count} web_status={result.web_status}"
    )
    return 0


def _compose_command(config: ComposeSmokeConfig, *args: str) -> list[str]:
    return ["docker", "compose", "-f", str(config.compose_file), *args]


def _run_command(args: Sequence[str], env: dict[str, str] | None = None) -> str:
    completed = subprocess.run(
        list(args),
        check=False,
        env=env,
        stderr=subprocess.STDOUT,
        stdout=subprocess.PIPE,
        text=True,
    )
    if completed.returncode != 0:
        command = " ".join(args)
        raise ComposeSmokeError(
            f"Command failed with exit code {completed.returncode}: {command}\n"
            f"{completed.stdout.strip()}"
        )
    return completed.stdout


def _get_json(url: str) -> Any:
    status, body = _get_text(url)
    if status < 200 or status >= 300:
        raise ComposeSmokeError(f"GET {url} returned HTTP {status}: {body[:500]}")
    return json.loads(body)


def _get_text(url: str) -> tuple[int, str]:
    request = urllib.request.Request(url, headers={"accept": "application/json,text/html"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def _wait_for(
    *,
    description: str,
    timeout_seconds: float,
    poll_interval_seconds: float,
    probe: Callable[[], Any | None],
    failure_message: str | None = None,
) -> Any:
    deadline = time.monotonic() + timeout_seconds
    last_error: str | None = None

    while time.monotonic() <= deadline:
        try:
            result = probe()
            if result is not None:
                return result
        except Exception as exc:
            last_error = str(exc)
        time.sleep(poll_interval_seconds)

    message = failure_message or f"Timed out waiting for {description}."
    if last_error:
        message = f"{message}\nLast error: {last_error}"
    raise ComposeSmokeError(message)


def _healthy_runtime_metadata(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        raise ComposeSmokeError("API health response is not an object.")
    required = ("status", "source_mode", "storage_backend", "connector_mode")
    missing = [field for field in required if not value.get(field)]
    if missing:
        raise ComposeSmokeError(f"API health response is missing fields: {missing}")
    if value["status"] != "ok":
        return None
    return value


def _non_empty_events(value: Any) -> list[Any] | None:
    events = _readable_collection(value)
    if events:
        return events
    return None


def _readable_collection(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ComposeSmokeError("Expected API response to be a JSON array.")
    return value


def _rendered_workbench(value: tuple[int, str]) -> tuple[int, str] | None:
    status, body = value
    if status < 200 or status >= 300:
        return None
    if "Factory Intelligence Platform" not in body and "__next" not in body:
        return None
    return status, body


def _connector_emitted_events(logs: str) -> str | None:
    matches = re.findall(r"emitted_events=(\d+)", logs)
    if any(int(match) > 0 for match in matches):
        return f"emitted_events={max(int(match) for match in matches)}"
    return None


def _parse_services(value: str) -> list[str]:
    return [line.strip() for line in value.splitlines() if line.strip()]


def _port_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.port is None:
        return "443" if parsed.scheme == "https" else "80"
    return str(parsed.port)


def _print_failure_diagnostics(config: ComposeSmokeConfig) -> None:
    commands = [
        _compose_command(config, "ps"),
        _compose_command(config, "logs", "--tail=100", "api"),
        _compose_command(config, "logs", "--tail=100", "connector-worker"),
        _compose_command(config, "logs", "--tail=100", "sentinel-worker"),
        _compose_command(config, "logs", "--tail=100", "web"),
    ]
    print("Useful recovery commands:", file=sys.stderr)
    print("  cd ../Demo-Factory && docker compose up -d --build", file=sys.stderr)
    print("  docker compose -f infra/docker/docker-compose.yml ps", file=sys.stderr)
    print("  curl http://localhost:8000/health", file=sys.stderr)
    for command in commands:
        try:
            output = _run_command(command, None)
        except Exception as exc:
            output = f"diagnostic command failed: {exc}"
        print(f"\n$ {' '.join(command)}\n{output}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
