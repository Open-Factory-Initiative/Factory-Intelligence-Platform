from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from factory_events import ProtocolConnectionProfile, validate_connection_profile

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "demo-factory-connection-profiles"
COMPOSE_FILE = REPO_ROOT / "infra" / "docker" / "docker-compose.yml"
RUNTIME_DOC = REPO_ROOT / "docs" / "runtime" / "DOCKER_COMPOSE.md"

INDIVIDUAL_FIXTURES = [
    ("opcua_demo_factory_profile.json", "opcua"),
    ("mqtt_demo_factory_profile.json", "mqtt"),
    ("bacnet_demo_factory_profile.json", "bacnet"),
]


def _load_fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _combined_profiles() -> list[dict[str, Any]]:
    return json.loads((FIXTURES / "connection_profiles.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(("fixture_name", "expected_protocol"), INDIVIDUAL_FIXTURES)
def test_demo_factory_connection_profile_fixtures_validate(
    fixture_name: str,
    expected_protocol: str,
) -> None:
    profile = validate_connection_profile(_load_fixture(fixture_name))

    assert profile.protocol == expected_protocol
    assert profile.id.startswith("demo_factory_")
    assert "Demo-Factory" in profile.name
    assert profile.mapping_reference.startswith("mappings/demo-factory/")
    assert "unmapped" in profile.mapping_reference
    assert "read-only" in (profile.description or "").lower()


def test_combined_demo_factory_fixture_store_matches_individual_fixtures() -> None:
    combined_profiles = _combined_profiles()
    individual_profiles = [_load_fixture(name) for name, _protocol in INDIVIDUAL_FIXTURES]

    assert combined_profiles == individual_profiles
    assert [validate_connection_profile(item).protocol for item in combined_profiles] == [
        "opcua",
        "mqtt",
        "bacnet",
    ]


def test_demo_factory_opcua_fixture_targets_configured_nodes_only() -> None:
    profile = validate_connection_profile(_load_fixture("opcua_demo_factory_profile.json"))

    assert profile.endpoint == "opc.tcp://host.docker.internal:4840/freeopcua/server/"
    assert profile.opcua is not None
    assert profile.opcua.security_mode == "none"
    assert profile.opcua.auth_secret_ref is None
    assert profile.opcua.client_certificate_ref is None
    assert profile.opcua.trusted_server_certificate_ref is None
    assert profile.opcua.node_ids == [
        "OpenFactoryDemoSite/Areas/CR-01/CR01/TemperaturePV",
        "OpenFactoryDemoSite/Areas/CR-01/CR01/RelativeHumidity",
        "OpenFactoryDemoSite/Areas/CR-01/CR01/DifferentialPressure",
        "OpenFactoryDemoSite/Areas/CR-01/CR01/ParticleCount05um",
        "OpenFactoryDemoSite/Areas/CR-01/CR01/EnvironmentalAlarm",
        "OpenFactoryDemoSite/Areas/FL-401/FL401/UnitsPerMinute",
    ]


def test_demo_factory_mqtt_fixture_targets_configured_topic_filters_only() -> None:
    profile = validate_connection_profile(_load_fixture("mqtt_demo_factory_profile.json"))

    assert profile.endpoint == "mqtt://host.docker.internal:1883"
    assert profile.mqtt is not None
    assert profile.mqtt.use_tls is False
    assert profile.mqtt.auth_secret_ref is None
    assert profile.mqtt.ca_certificate_ref is None
    assert profile.mqtt.client_certificate_ref is None
    assert profile.mqtt.topic_filters == [
        "spBv1.0/OpenFactory/DBIRTH/DemoEdgeNode/CR-01",
        "spBv1.0/OpenFactory/DDATA/DemoEdgeNode/CR-01",
    ]
    assert all(topic != "spBv1.0/OpenFactory/#" for topic in profile.mqtt.topic_filters)


def test_demo_factory_bacnet_fixture_targets_configured_object_references_only() -> None:
    profile = validate_connection_profile(_load_fixture("bacnet_demo_factory_profile.json"))

    assert profile.endpoint == "host.docker.internal:47808"
    assert profile.enabled is False
    assert profile.health_state == "disabled"
    assert profile.bacnet is not None
    assert profile.bacnet.object_references == [
        "analogInput:1.presentValue",
        "analogInput:2.presentValue",
        "analogInput:3.presentValue",
        "analogInput:4.presentValue",
        "binaryInput:1.presentValue",
        "binaryInput:2.presentValue",
    ]


def test_demo_factory_fixtures_do_not_include_secrets_or_production_values() -> None:
    serialized = json.dumps(_combined_profiles()).lower()

    forbidden_terms = [
        "password",
        "private_key",
        "certificate_pem",
        "token",
        "customer",
        "production",
        "writeback",
    ]

    for term in forbidden_terms:
        assert term not in serialized
    assert re.search(r"\bqms\b", serialized) is None
    assert re.search(r"\bmes\b", serialized) is None


def test_compose_and_docs_explain_fixture_store_loading() -> None:
    compose = COMPOSE_FILE.read_text(encoding="utf-8")
    runtime_doc = RUNTIME_DOC.read_text(encoding="utf-8")

    assert "FACTORY_CONNECTION_PROFILES_STORE" in compose
    assert "DEMO_FACTORY_MQTT_ENDPOINT" in compose
    assert "DEMO_FACTORY_BACNET_ENDPOINT" in compose
    assert "opc.tcp://host.docker.internal:4840/freeopcua/server/" in compose
    assert "packages/test-fixtures/demo-factory-connection-profiles/" in runtime_doc
    assert "connection_profiles.json" in runtime_doc
    assert "host.docker.internal" in runtime_doc


def test_combined_fixture_store_can_be_loaded_as_protocol_profiles() -> None:
    profiles = [ProtocolConnectionProfile.model_validate(item) for item in _combined_profiles()]

    assert {profile.id for profile in profiles} == {
        "demo_factory_opcua_readonly",
        "demo_factory_mqtt_readonly",
        "demo_factory_bacnet_readonly",
    }
