from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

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
