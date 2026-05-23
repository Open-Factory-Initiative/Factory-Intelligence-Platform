from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ADR = REPO_ROOT / "docs" / "decisions" / "0002-production-protocol-connector-architecture.md"
ADR_INDEX = REPO_ROOT / "docs" / "decisions" / "README.md"


def _content() -> str:
    return ADR.read_text(encoding="utf-8")


def test_production_connector_adr_exists_and_is_indexed() -> None:
    assert ADR.exists()
    assert "0002-production-protocol-connector-architecture.md" in ADR_INDEX.read_text(
        encoding="utf-8"
    )


def test_production_connector_adr_defines_read_only_protocol_boundary() -> None:
    content = _content()

    required_terms = [
        "read-only-by-default connector boundary",
        "OPC-UA",
        "MQTT",
        "BACnet",
        "Connection profiles",
        "FactoryEvent",
        "ingestion layer",
        "must not expose raw credentials",
        "private keys",
        "certificate bodies",
    ]

    for term in required_terms:
        assert term in content


def test_production_connector_adr_rejects_unsafe_industrial_actions() -> None:
    content = _content()

    rejected_actions = [
        "write to PLCs",
        "write to PLCs, DCS, SCADA, OPC UA nodes, MQTT topics, or BACnet objects",
        "change machine parameters",
        "perform arbitrary tag writes",
        "release, quarantine, or otherwise disposition product",
        "create, close, or update QMS/MES records",
        "create production CAPA records",
        "claim production readiness or validated status",
    ]

    for action in rejected_actions:
        assert action in content


def test_production_connector_adr_defines_test_connection_and_audit_expectations() -> None:
    content = _content()

    required_terms = [
        "The test connection action is a read-only diagnostic.",
        "OPC-UA: connect",
        "MQTT: connect to the broker",
        "BACnet: read configured device/object properties",
        "actor or local user identity",
        "connection profile ID and protocol",
        "create, update, disable, enable, or test",
        "redacted error details",
    ]

    for term in required_terms:
        assert term in content
