import json
from pathlib import Path
from typing import Any

from factory_api.connection_profiles import serialize_connection_profile_for_browser
from factory_api.connection_tests import (
    test_connection_profile_data as _test_connection_profile_data,
)
from factory_events import validate_connection_profile

REPO_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"


def _content(path: str) -> str:
    return (REPO_ROOT / path).read_text(encoding="utf-8")


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _raw_reference_values(value: Any) -> set[str]:
    if isinstance(value, list):
        return set().union(*(_raw_reference_values(item) for item in value))
    if isinstance(value, dict):
        refs = {value["ref"]} if isinstance(value.get("ref"), str) else set()
        return refs.union(*(_raw_reference_values(item) for item in value.values()))
    return set()


def test_issue_206_profile_contract_covers_protocols_and_redacts_browser_refs() -> None:
    profiles = [
        validate_connection_profile(_json(path))
        for path in sorted(PROFILE_FIXTURES.glob("*_connection_profile.json"))
    ]

    assert {profile.protocol for profile in profiles} == {"opcua", "mqtt", "bacnet"}

    for profile in profiles:
        raw_profile = profile.model_dump(mode="json")
        browser_profile = serialize_connection_profile_for_browser(profile)
        browser_payload = json.dumps(browser_profile, sort_keys=True)

        for raw_ref in _raw_reference_values(raw_profile):
            assert raw_ref not in browser_payload
        if _raw_reference_values(raw_profile):
            assert '"configured": true' in browser_payload
            assert '"purpose":' in browser_payload


def test_issue_206_test_connection_results_are_read_only_structured_and_redacted() -> None:
    profile = _json(PROFILE_FIXTURES / "opcua_connection_profile.json")
    profile["endpoint"] = "opc.tcp://operator:secret-password@unreachable.local:4840/ofi"

    result = _test_connection_profile_data(profile).model_dump(mode="json")

    assert result["connection_id"] == "conn_opcua_filler_1"
    assert result["protocol"] == "opcua"
    assert result["status"] == "failed"
    assert result["checked_at"]
    assert result["duration_ms"] >= 0
    assert result["diagnostics"] == {
        "attempted": True,
        "error_type": "ConnectionError",
        "read_only": True,
    }
    assert "secret-password" not in json.dumps(result)
    assert "opc.tcp://<redacted>@unreachable.local:4840/ofi" in result["message"]


def test_issue_206_operator_console_includes_protocol_and_sentinel_workflows() -> None:
    layout = _content("apps/web/app/layout.tsx")
    navigation = _content("apps/web/app/components/operator-navigation.tsx")
    shell = f"{layout}\n{navigation}"
    connections = _content("apps/web/app/connections/connections-workspace.tsx")
    diagnostics = _content(
        "apps/web/app/protocol-diagnostics/protocol-diagnostics-workspace.tsx"
    )
    tag_source = _content("apps/web/app/tag-source-browser/tag-source-browser-workspace.tsx")

    for expected in [
        "operator-sidebar",
        "Workbench status strip",
        "Global operations toolbar",
        "Configure Connections",
    ]:
        assert expected in layout

    for expected in [
        "Sentinel workflows",
        "Protocol operations",
        'href: "/connections"',
        'href: "/protocol-diagnostics"',
        'href: "/tag-source-browser"',
        'href: "/process-sentinel"',
    ]:
        assert expected in shell

    for expected in [
        "Data freshness",
        "Historian",
        "productCopy.dataHealthLabel",
        "Configure Connections",
    ]:
        assert expected in layout

    assert "OPC-UA controls" in connections
    assert "MQTT controls" in connections
    assert "BACnet controls" in connections
    assert "raw passwords, tokens, private keys, or certificate" in connections
    assert "Connection Diagnostics" in diagnostics
    assert "Source Mapping Table" in diagnostics
    assert "This page reads FIP API data only" in diagnostics
    assert "Tag/Source Browser" in tag_source
    assert "Grouped by:" in tag_source
    assert "Source Details" in tag_source


def test_issue_206_read_only_adapters_emit_normalized_factory_events() -> None:
    adapters = {
        "bacnet": _content("services/ingestion/factory_ingestion/bacnet_read_only_adapter.py"),
        "mqtt": _content("services/ingestion/factory_ingestion/mqtt_read_only_adapter.py"),
        "opcua": _content("services/ingestion/factory_ingestion/opcua_read_only_adapter.py"),
    }

    for protocol, adapter_source in adapters.items():
        assert f"run_{protocol}_read_only_adapter" in adapter_source
        assert "EventEnvelope" in adapter_source
        assert "ProcessMeasurementPayload" in adapter_source
        assert "process.measurement.recorded" in adapter_source
        assert f"{protocol}-read-only-adapter" in adapter_source
        assert "events_store_path" in adapter_source


def test_issue_206_safety_docs_reject_writeback_and_production_readiness_claims() -> None:
    safety_docs = "\n".join(
        [
            _content("docs/ARCHITECTURE.md"),
            _content("docs/CONNECTOR_SAFETY_MODEL.md"),
            _content("docs/SECURITY_MODEL.md"),
            _content("docs/decisions/0002-production-protocol-connector-architecture.md"),
        ]
    )

    for expected in [
        "read-only by default",
        "No arbitrary tag writes",
        "No product release, quarantine, hold, or other product disposition",
        "No QMS/MES writeback",
        "No production-readiness",
        "must not expose raw credentials",
        "Local Demo-Factory endpoints are development and test fixtures only",
    ]:
        assert expected in safety_docs
