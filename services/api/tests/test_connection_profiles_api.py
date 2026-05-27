from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from factory_api.main import create_app
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"


def load_profile(name: str) -> dict[str, Any]:
    return json.loads((PROFILE_FIXTURES / name).read_text(encoding="utf-8"))


def client_for(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            events_store_path=tmp_path / "events.jsonl",
            sentinel_state_dir=tmp_path / "sentinel",
            connection_profiles_store_path=tmp_path / "connection_profiles.json",
        )
    )


def test_connection_profile_create_list_and_detail_are_redacted(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")

    create_response = client.post("/connection-profiles", json=profile)
    list_response = client.get("/connection-profiles")
    detail_response = client.get(f"/connection-profiles/{profile['id']}")

    assert create_response.status_code == 201
    assert list_response.status_code == 200
    assert detail_response.status_code == 200
    assert list_response.json() == [detail_response.json()]
    assert detail_response.json()["id"] == "conn_opcua_filler_1"
    assert detail_response.json()["protocol"] == "opcua"
    assert detail_response.json()["opcua"]["auth_secret_ref"] == {
        "configured": True,
        "purpose": "username_password",
    }
    assert detail_response.json()["opcua"]["client_certificate_ref"] == {
        "configured": True,
        "purpose": "client_certificate",
    }
    serialized_response = json.dumps(detail_response.json())
    assert "local/opcua/filler-1/user" not in serialized_response
    assert "local/opcua/filler-1/client-cert" not in serialized_response
    assert "local/opcua/filler-1/server-cert" not in serialized_response


def test_connection_profile_create_persists_unredacted_references_locally(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("mqtt_connection_profile.json")
    store_path = tmp_path / "connection_profiles.json"

    response = client.post("/connection-profiles", json=profile)

    assert response.status_code == 201
    stored_profiles = json.loads(store_path.read_text(encoding="utf-8"))
    assert stored_profiles[0]["id"] == "conn_mqtt_packaging_uns"
    assert stored_profiles[0]["mqtt"]["auth_secret_ref"]["ref"] == (
        "local/mqtt/packaging/client-auth"
    )
    assert "local/mqtt/packaging/client-auth" not in json.dumps(response.json())


def test_connection_profile_update_returns_redacted_references_and_keeps_local_refs(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("mqtt_connection_profile.json")
    store_path = tmp_path / "connection_profiles.json"
    client.post("/connection-profiles", json=profile)
    updated_profile = copy.deepcopy(profile)
    updated_profile["name"] = "Packaging UNS MQTT Updated"
    updated_profile["updated_at"] = "2026-05-23T12:05:00Z"
    updated_profile["mqtt"]["auth_secret_ref"]["ref"] = "local/mqtt/packaging/new-client-auth"
    updated_profile["mqtt"]["ca_certificate_ref"]["ref"] = "local/mqtt/packaging/new-ca-cert"
    updated_profile["mqtt"]["client_certificate_ref"]["ref"] = (
        "local/mqtt/packaging/new-client-cert"
    )

    response = client.put(f"/connection-profiles/{profile['id']}", json=updated_profile)

    assert response.status_code == 200
    body = response.json()
    assert body["mqtt"]["auth_secret_ref"] == {
        "configured": True,
        "purpose": "username_password",
    }
    assert body["mqtt"]["ca_certificate_ref"] == {
        "configured": True,
        "purpose": "ca_certificate",
    }
    assert body["mqtt"]["client_certificate_ref"] == {
        "configured": True,
        "purpose": "client_certificate",
    }
    serialized_response = json.dumps(body)
    assert "local/mqtt/packaging/new-client-auth" not in serialized_response
    assert "local/mqtt/packaging/new-ca-cert" not in serialized_response
    assert "local/mqtt/packaging/new-client-cert" not in serialized_response
    stored_profiles = json.loads(store_path.read_text(encoding="utf-8"))
    assert stored_profiles[0]["mqtt"]["auth_secret_ref"]["ref"] == (
        "local/mqtt/packaging/new-client-auth"
    )
    assert stored_profiles[0]["mqtt"]["ca_certificate_ref"]["ref"] == (
        "local/mqtt/packaging/new-ca-cert"
    )
    assert stored_profiles[0]["mqtt"]["client_certificate_ref"]["ref"] == (
        "local/mqtt/packaging/new-client-cert"
    )


def test_connection_profile_update_replaces_existing_profile(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("mqtt_connection_profile.json")
    client.post("/connection-profiles", json=profile)
    updated_profile = copy.deepcopy(profile)
    updated_profile["name"] = "Packaging UNS MQTT Updated"
    updated_profile["description"] = "Updated read-only MQTT subscription."
    updated_profile["updated_at"] = "2026-05-23T12:05:00Z"

    update_response = client.put(f"/connection-profiles/{profile['id']}", json=updated_profile)
    detail_response = client.get(f"/connection-profiles/{profile['id']}")

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Packaging UNS MQTT Updated"
    assert detail_response.json()["description"] == "Updated read-only MQTT subscription."
    assert len(client.get("/connection-profiles").json()) == 1


def test_connection_profile_disable_and_delete_behavior(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("bacnet_connection_profile.json")
    profile["enabled"] = True
    profile["health_state"] = "unknown"
    client.post("/connection-profiles", json=profile)

    disable_response = client.post(f"/connection-profiles/{profile['id']}/disable")
    detail_response = client.get(f"/connection-profiles/{profile['id']}")
    delete_response = client.delete(f"/connection-profiles/{profile['id']}")
    missing_response = client.get(f"/connection-profiles/{profile['id']}")

    assert disable_response.status_code == 200
    assert disable_response.json()["enabled"] is False
    assert disable_response.json()["health_state"] == "disabled"
    assert detail_response.json()["enabled"] is False
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404
    assert missing_response.json()["error"]["code"] == "connection_profile_not_found"


def test_connection_profile_validation_failure_does_not_store_profile(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    profile["protocol"] = "mqtt"

    response = client.post("/connection-profiles", json=profile)

    assert response.status_code == 422
    assert client.get("/connection-profiles").json() == []
    assert not (tmp_path / "connection_profiles.json").exists()


def test_connection_profile_validation_error_does_not_echo_raw_secret(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    profile["opcua"]["auth_secret_ref"]["password"] = "super-secret-value"

    response = client.post("/connection-profiles", json=profile)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_failed"
    assert "super-secret-value" not in response.text


def test_connection_profile_validation_error_does_not_echo_raw_certificate(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    profile["opcua"]["client_certificate_ref"]["certificate_pem"] = "raw-certificate-body"

    response = client.post("/connection-profiles", json=profile)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_validation_failed"
    assert "raw-certificate-body" not in response.text


def test_connection_profile_rejects_duplicate_and_path_id_mismatch(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    client.post("/connection-profiles", json=profile)

    duplicate_response = client.post("/connection-profiles", json=profile)
    mismatch_response = client.put("/connection-profiles/different-id", json=profile)

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["error"]["code"] == "connection_profile_exists"
    assert mismatch_response.status_code == 409
    assert mismatch_response.json()["error"]["code"] == "connection_profile_id_mismatch"


def test_connection_profile_update_and_delete_missing_profiles_return_not_found(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")

    update_response = client.put(f"/connection-profiles/{profile['id']}", json=profile)
    disable_response = client.post(f"/connection-profiles/{profile['id']}/disable")
    delete_response = client.delete(f"/connection-profiles/{profile['id']}")

    assert update_response.status_code == 404
    assert disable_response.status_code == 404
    assert delete_response.status_code == 404
    assert update_response.json()["error"]["code"] == "connection_profile_not_found"


def test_connection_profile_create_does_not_start_ingestion(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    events_store_path = tmp_path / "events.jsonl"

    response = client.post("/connection-profiles", json=profile)

    assert response.status_code == 201
    assert not events_store_path.exists()


@pytest.mark.parametrize(
    ("fixture_name", "expected_protocol", "expected_diagnostic_key"),
    [
        ("opcua_connection_profile.json", "opcua", "node_count"),
        ("mqtt_connection_profile.json", "mqtt", "topic_filter_count"),
        ("bacnet_connection_profile.json", "bacnet", "object_count"),
    ],
)
def test_connection_profile_test_endpoint_returns_read_only_success_for_each_protocol(
    tmp_path: Path,
    fixture_name: str,
    expected_protocol: str,
    expected_diagnostic_key: str,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile(fixture_name)
    profile["enabled"] = True
    client.post("/connection-profiles", json=profile)

    response = client.post(f"/connection-profiles/{profile['id']}/test")

    assert response.status_code == 200
    result = response.json()
    assert result["connection_id"] == profile["id"]
    assert result["protocol"] == expected_protocol
    assert result["status"] == "healthy"
    assert result["duration_ms"] >= 0
    assert result["checked_at"]
    assert result["message"] == "Read-only connection test completed."
    assert result["diagnostics"]["attempted"] is True
    assert result["diagnostics"]["read_only"] is True
    assert expected_diagnostic_key in result["diagnostics"]
    assert "write" not in json.dumps(result["diagnostics"]).lower()
    assert "local/" not in json.dumps(result)
    assert not (tmp_path / "events.jsonl").exists()


def test_connection_profile_test_endpoint_reports_unreachable_target_with_redacted_error(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    profile = load_profile("opcua_connection_profile.json")
    profile["endpoint"] = "opc.tcp://operator:secret-password@unreachable.local:4840/ofi?token=abc"
    client.post("/connection-profiles", json=profile)

    response = client.post(f"/connection-profiles/{profile['id']}/test")

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "failed"
    assert result["protocol"] == "opcua"
    assert result["diagnostics"]["attempted"] is True
    assert result["diagnostics"]["read_only"] is True
    assert result["diagnostics"]["error_type"] == "ConnectionError"
    assert "unreachable" in result["message"]
    serialized = json.dumps(result)
    assert "secret-password" not in serialized
    assert "token=abc" not in serialized
    assert "<redacted>" in serialized


def test_connection_profile_test_endpoint_reports_invalid_stored_profile(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)
    store_path = tmp_path / "connection_profiles.json"
    invalid_profile = load_profile("opcua_connection_profile.json")
    invalid_profile["protocol"] = "mqtt"
    store_path.write_text(json.dumps([invalid_profile]), encoding="utf-8")

    response = client.post(f"/connection-profiles/{invalid_profile['id']}/test")

    assert response.status_code == 200
    result = response.json()
    assert result["connection_id"] == invalid_profile["id"]
    assert result["protocol"] == "mqtt"
    assert result["status"] == "invalid"
    assert result["message"] == "Connection profile failed shared schema validation."
    assert result["diagnostics"]["validation_errors"]


def test_connection_profile_test_endpoint_skips_disabled_profile(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    profile = load_profile("bacnet_connection_profile.json")
    profile["enabled"] = False
    profile["health_state"] = "disabled"
    client.post("/connection-profiles", json=profile)

    response = client.post(f"/connection-profiles/{profile['id']}/test")

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "disabled"
    assert result["protocol"] == "bacnet"
    assert result["message"] == "Connection profile is disabled; no protocol test was attempted."
    assert result["diagnostics"] == {
        "read_only": True,
        "attempted": False,
        "reason": "disabled_profile",
    }


def test_connection_profile_test_endpoint_returns_not_found_for_missing_profile(
    tmp_path: Path,
) -> None:
    client = client_for(tmp_path)

    response = client.post("/connection-profiles/missing-profile/test")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "connection_profile_not_found",
            "message": "Connection profile not found: missing-profile",
        }
    }
