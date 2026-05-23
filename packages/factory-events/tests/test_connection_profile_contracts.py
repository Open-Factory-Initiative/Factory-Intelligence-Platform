from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from factory_events import validate_connection_profile
from pydantic import ValidationError

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"

VALID_PROFILE_FIXTURES = [
    ("opcua_connection_profile.json", "opcua"),
    ("mqtt_connection_profile.json", "mqtt"),
    ("bacnet_connection_profile.json", "bacnet"),
]


def load_fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text())


@pytest.mark.parametrize(("fixture_name", "expected_protocol"), VALID_PROFILE_FIXTURES)
def test_valid_connection_profile_fixtures_validate(
    fixture_name: str,
    expected_protocol: str,
) -> None:
    profile = validate_connection_profile(load_fixture(fixture_name))

    assert profile.protocol == expected_protocol
    assert profile.id
    assert profile.name
    assert profile.endpoint
    assert profile.mapping_reference
    assert profile.created_at <= profile.updated_at


def test_opcua_profile_defines_read_settings_and_secret_references() -> None:
    profile = validate_connection_profile(load_fixture("opcua_connection_profile.json"))

    assert profile.protocol == "opcua"
    assert profile.acquisition.mode == "poll"
    assert profile.acquisition.poll_interval_seconds == 5
    assert profile.opcua is not None
    assert profile.opcua.node_ids == [
        "ns=2;s=Packaging.Line1.Filler1.FillWeight",
        "ns=2;s=Packaging.Line1.Filler1.Temperature",
    ]
    assert profile.opcua.auth_secret_ref is not None
    assert profile.opcua.auth_secret_ref.ref == "local/opcua/filler-1/user"
    assert profile.opcua.client_certificate_ref is not None


def test_mqtt_profile_requires_subscription_settings() -> None:
    profile = validate_connection_profile(load_fixture("mqtt_connection_profile.json"))

    assert profile.protocol == "mqtt"
    assert profile.acquisition.mode == "subscribe"
    assert profile.acquisition.subscription_interval_seconds == 1
    assert profile.mqtt is not None
    assert profile.mqtt.topic_filters == [
        "ofi/site_demo/packaging/line_1/+/telemetry",
        "ofi/site_demo/packaging/line_1/+/quality",
    ]


def test_bacnet_profile_defines_poll_settings_and_object_references() -> None:
    profile = validate_connection_profile(load_fixture("bacnet_connection_profile.json"))

    assert profile.protocol == "bacnet"
    assert profile.enabled is False
    assert profile.health_state == "disabled"
    assert profile.acquisition.mode == "poll"
    assert profile.bacnet is not None
    assert profile.bacnet.device_instance == 12001
    assert profile.bacnet.object_references == [
        "analogInput:1.presentValue",
        "analogInput:2.presentValue",
    ]


def test_profile_rejects_protocol_config_mismatch() -> None:
    profile = load_fixture("opcua_connection_profile.json")
    profile["protocol"] = "mqtt"

    with pytest.raises(ValidationError, match="profile.protocol must match exactly one"):
        validate_connection_profile(profile)


def test_profile_rejects_mqtt_polling_combination() -> None:
    profile = load_fixture("mqtt_connection_profile.json")
    profile["acquisition"] = {"mode": "poll", "poll_interval_seconds": 15}

    with pytest.raises(ValidationError, match="mqtt profiles must use subscribe acquisition"):
        validate_connection_profile(profile)


def test_profile_rejects_raw_secret_values() -> None:
    profile = load_fixture("opcua_connection_profile.json")
    profile["opcua"]["auth_secret_ref"]["password"] = "not-allowed"

    with pytest.raises(ValidationError) as error:
        validate_connection_profile(profile)

    errors = error.value.errors()
    assert any(item["loc"] == ("opcua", "auth_secret_ref", "password") for item in errors)


def test_redacted_serialization_returns_references_without_raw_secret_fields() -> None:
    profile = validate_connection_profile(load_fixture("mqtt_connection_profile.json"))

    redacted = profile.to_redacted_dict()

    assert redacted["mqtt"]["auth_secret_ref"] == {
        "ref": "local/mqtt/packaging/client-auth",
        "purpose": "username_password",
    }
    serialized = json.dumps(redacted)
    assert "password" not in serialized.lower().replace("username_password", "")
    assert "private_key" not in serialized.lower()
    assert "certificate_pem" not in serialized.lower()
