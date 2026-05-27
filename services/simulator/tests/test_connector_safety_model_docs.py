from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CONNECTOR_SAFETY = REPO_ROOT / "docs" / "CONNECTOR_SAFETY_MODEL.md"
ARCHITECTURE = REPO_ROOT / "docs" / "ARCHITECTURE.md"
SECURITY = REPO_ROOT / "docs" / "SECURITY_MODEL.md"
DEVELOPMENT = REPO_ROOT / "docs" / "DEVELOPMENT.md"


def _content(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_connector_safety_model_exists_and_is_linked_from_core_docs() -> None:
    assert CONNECTOR_SAFETY.exists()

    connector_doc = "docs/CONNECTOR_SAFETY_MODEL.md"
    assert connector_doc in _content(ARCHITECTURE)
    assert connector_doc in _content(SECURITY)
    assert connector_doc in _content(DEVELOPMENT)


def test_connector_safety_model_documents_read_only_profile_assumptions() -> None:
    content = _content(CONNECTOR_SAFETY)

    required_terms = [
        "read-only by default",
        "OPC-UA",
        "MQTT",
        "BACnet",
        "ProtocolConnectionProfile",
        "opcua.node_ids",
        "mqtt.topic_filters",
        "bacnet.object_references",
        "FactoryEvent",
        "mapping_reference",
        "Disabled profiles",
        "redact secret and certificate reference names",
    ]

    for term in required_terms:
        assert term in content


def test_connector_safety_model_rejects_writeback_and_disposition_scope() -> None:
    content = _content(CONNECTOR_SAFETY)

    rejected_scope = [
        "No writeback to PLCs",
        "No arbitrary tag writes",
        "No machine parameter changes",
        "No product release, quarantine, hold, or other product disposition",
        "No QMS/MES writeback",
        "No production-readiness",
    ]

    for term in rejected_scope:
        assert term in content


def test_connector_safety_model_documents_local_demo_factory_fixture_endpoints() -> None:
    content = _content(CONNECTOR_SAFETY)

    required_terms = [
        "development and test fixtures",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8001",
        "http://127.0.0.1:3001",
        "opc.tcp://localhost:4840/freeopcua/server/",
        "mqtt://localhost:1883",
        "localhost:47808",
        "~/Documents/Open Factory Initiative/Demo-Factory",
        "does not inspect Demo-Factory runtime state directly",
    ]

    for term in required_terms:
        assert term in content
