from __future__ import annotations

import re
from datetime import UTC, datetime
from time import perf_counter
from typing import Any, Literal, Protocol

from factory_events import ProtocolConnectionProfile, validate_connection_profile
from pydantic import BaseModel, ConfigDict, Field, ValidationError

ConnectionTestStatus = Literal["healthy", "failed", "disabled", "invalid"]

SECRET_VALUE_PATTERN = re.compile(
    r"(?i)(password|token|private[_-]?key|certificate|cert)([=:])([^@\s,;]+)"
)
URL_CREDENTIAL_PATTERN = re.compile(r"(://)([^/@:]+):([^/@]+)@")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ConnectionTestResult(StrictModel):
    connection_id: str = Field(min_length=1)
    protocol: str = Field(min_length=1)
    status: ConnectionTestStatus
    checked_at: datetime
    duration_ms: float = Field(ge=0)
    message: str = Field(min_length=1)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class ProtocolTestClient(Protocol):
    def test(self, profile: ProtocolConnectionProfile) -> dict[str, Any]:
        ...


class FakeProtocolTestClient:
    def test(self, profile: ProtocolConnectionProfile) -> dict[str, Any]:
        if _looks_unreachable(profile.endpoint):
            msg = f"{profile.protocol} endpoint is unreachable: {profile.endpoint}"
            raise ConnectionError(redact_sensitive_text(msg))

        if profile.protocol == "opcua":
            if profile.opcua is None:
                msg = "OPC-UA profile is missing its config block"
                raise ValueError(msg)
            return {
                "read_only": True,
                "allowed_operations": ["connect", "read_configured_nodes"],
                "node_count": len(profile.opcua.node_ids),
                "security_mode": profile.opcua.security_mode,
                "security_policy_configured": profile.opcua.security_policy is not None,
            }
        if profile.protocol == "mqtt":
            if profile.mqtt is None:
                msg = "MQTT profile is missing its config block"
                raise ValueError(msg)
            return {
                "read_only": True,
                "allowed_operations": ["connect", "subscribe_configured_topics"],
                "topic_filter_count": len(profile.mqtt.topic_filters),
                "qos": profile.mqtt.qos,
                "tls_enabled": profile.mqtt.use_tls,
            }
        if profile.protocol == "bacnet":
            if profile.bacnet is None:
                msg = "BACnet profile is missing its config block"
                raise ValueError(msg)
            return {
                "read_only": True,
                "allowed_operations": ["connect", "read_configured_objects"],
                "device_instance": profile.bacnet.device_instance,
                "object_count": len(profile.bacnet.object_references),
                "network_number_configured": profile.bacnet.network_number is not None,
            }

        msg = f"Unsupported protocol: {profile.protocol}"
        raise ValueError(msg)


def test_connection_profile_data(
    profile_data: dict[str, Any],
    *,
    client: ProtocolTestClient | None = None,
) -> ConnectionTestResult:
    started = perf_counter()
    checked_at = datetime.now(UTC)
    connection_id = str(profile_data.get("id") or "unknown")
    protocol = str(profile_data.get("protocol") or "unknown")

    try:
        profile = validate_connection_profile(profile_data)
    except ValidationError as exc:
        return _result(
            connection_id=connection_id,
            protocol=protocol,
            status="invalid",
            checked_at=checked_at,
            started=started,
            message="Connection profile failed shared schema validation.",
            diagnostics={
                "validation_errors": [
                    {
                        "loc": list(error["loc"]),
                        "msg": str(error["msg"]),
                        "type": str(error["type"]),
                    }
                    for error in exc.errors()
                ]
            },
        )

    if not profile.enabled:
        return _result(
            connection_id=profile.id,
            protocol=profile.protocol,
            status="disabled",
            checked_at=checked_at,
            started=started,
            message="Connection profile is disabled; no protocol test was attempted.",
            diagnostics={
                "read_only": True,
                "attempted": False,
                "reason": "disabled_profile",
            },
        )

    test_client = client or FakeProtocolTestClient()
    try:
        diagnostics = test_client.test(profile)
    except (ConnectionError, TimeoutError, ValueError) as exc:
        return _result(
            connection_id=profile.id,
            protocol=profile.protocol,
            status="failed",
            checked_at=checked_at,
            started=started,
            message=redact_sensitive_text(str(exc)),
            diagnostics={
                "read_only": True,
                "attempted": True,
                "error_type": type(exc).__name__,
            },
        )

    return _result(
        connection_id=profile.id,
        protocol=profile.protocol,
        status="healthy",
        checked_at=checked_at,
        started=started,
        message="Read-only connection test completed.",
        diagnostics={
            "attempted": True,
            "endpoint_checked": True,
            **redact_diagnostics(diagnostics),
        },
    )


def _result(
    *,
    connection_id: str,
    protocol: str,
    status: ConnectionTestStatus,
    checked_at: datetime,
    started: float,
    message: str,
    diagnostics: dict[str, Any],
) -> ConnectionTestResult:
    return ConnectionTestResult(
        connection_id=connection_id,
        protocol=protocol,
        status=status,
        checked_at=checked_at,
        duration_ms=round((perf_counter() - started) * 1000, 3),
        message=redact_sensitive_text(message),
        diagnostics=redact_diagnostics(diagnostics),
    )


def redact_diagnostics(value: Any) -> Any:
    if isinstance(value, str):
        return redact_sensitive_text(value)
    if isinstance(value, list):
        return [redact_diagnostics(item) for item in value]
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            lowered = key.lower()
            if any(term in lowered for term in ("password", "token", "private_key", "certificate")):
                redacted[key] = "<redacted>"
            else:
                redacted[key] = redact_diagnostics(item)
        return redacted
    return value


def redact_sensitive_text(value: str) -> str:
    value = URL_CREDENTIAL_PATTERN.sub(r"\1<redacted>@", value)
    return SECRET_VALUE_PATTERN.sub(
        lambda match: f"{match.group(1)}{match.group(2)}<redacted>",
        value,
    )


def _looks_unreachable(endpoint: str) -> bool:
    lowered = endpoint.lower()
    return any(token in lowered for token in ("unreachable", "offline", "timeout", "invalid-host"))
