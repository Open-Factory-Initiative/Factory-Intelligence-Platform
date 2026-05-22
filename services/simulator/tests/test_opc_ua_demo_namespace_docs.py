from __future__ import annotations

import json
import re
from pathlib import Path

from factory_events import FactoryEvent, validate_event
from factory_simulator.scenarios import scenario_definition_for

REPO_ROOT = Path(__file__).resolve().parents[3]
NAMESPACE_DOC = REPO_ROOT / "docs" / "demo" / "OPC_UA_DEMO_NAMESPACE.md"
MANUFACTURER_RUNBOOK = REPO_ROOT / "docs" / "demo" / "MANUFACTURER_DEMO_RUNBOOK.md"


def _content() -> str:
    return NAMESPACE_DOC.read_text(encoding="utf-8")


def _factory_event_examples() -> list[FactoryEvent]:
    content = _content()
    blocks = re.findall(r"```json\n(.*?)\n```", content, flags=re.DOTALL)
    return [validate_event(json.loads(block)) for block in blocks]


def test_opc_ua_demo_namespace_exists_and_is_linked() -> None:
    assert NAMESPACE_DOC.exists()
    assert "docs/demo/OPC_UA_DEMO_NAMESPACE.md" in MANUFACTURER_RUNBOOK.read_text(
        encoding="utf-8"
    )


def test_opc_ua_demo_namespace_defines_demo_boundary_and_context() -> None:
    content = _content()
    scenario = scenario_definition_for("fill_weight_drift_demo")

    required_terms = [
        "intentionally small and demo-specific",
        "not a production namespace-browsing design",
        "not a general tag-mapping UI",
        "not a full connector configuration framework",
        "simulator-backed",
        "human-reviewed",
        "urn:open-factory-initiative:factory-intelligence-platform:demo",
        "ns=2",
        scenario.line_context.site_id,
        scenario.line_context.area_id,
        scenario.line_context.line_id,
        scenario.line_context.work_order_id,
        scenario.line_context.batch_id,
        scenario.product.product_id,
        scenario.product.product_name,
        "Product context belongs to the demo scenario",
    ]

    for term in required_terms:
        assert term in content


def test_opc_ua_demo_namespace_defines_required_tags_and_node_ids() -> None:
    content = _content()

    expected_terms = [
        "filler_f_201.fill_weight",
        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight",
        "FillWeight",
        "Fill Weight",
        "495.0",
        "505.0",
        "500.0",
        "+0.33 g",
        "filler_f_201.filler_nozzle_pressure",
        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure",
        "NozzlePressure",
        "Filler Nozzle Pressure",
        "1.9",
        "2.4",
        "2.1",
        "+0.01 bar",
        "checkweigher_cw_201.final_fill_weight",
        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.CheckweigherCW201.FinalFillWeight",
        "FinalFillWeight",
        "Final Fill Weight",
        "inline_check",
        "quality.measurement.recorded",
        "process.measurement.recorded",
    ]

    for term in expected_terms:
        assert term in content


def test_opc_ua_demo_namespace_examples_validate_against_factory_event_contracts() -> None:
    events = _factory_event_examples()

    assert len(events) == 3
    assert [event.event_type for event in events] == [
        "process.measurement.recorded",
        "process.measurement.recorded",
        "quality.measurement.recorded",
    ]
    assert all(event.schema_version == "1.0.0" for event in events)
    assert all(event.metadata.simulated is True for event in events)


def test_opc_ua_demo_namespace_examples_cover_fill_weight_drift_detection_needs() -> None:
    events = _factory_event_examples()
    fill_weight_events = [
        event
        for event in events
        if event.event_type == "process.measurement.recorded"
        and event.payload.signal_id == "fill_weight"
    ]
    quality_events = [
        event for event in events if event.event_type == "quality.measurement.recorded"
    ]

    assert len(fill_weight_events) == 2
    assert len(quality_events) == 1

    for event in fill_weight_events:
        assert event.context.site_id == "greenville_demo_site"
        assert event.context.area_id == "packaging_area"
        assert event.context.line_id == "line_2"
        assert event.context.asset_id == "filler_f_201"
        assert event.context.work_order_id == "WO-DEMO-1007"
        assert event.context.batch_id == "BATCH-DEMO-1007"
        assert event.payload.tag_name == "filler_f_201.fill_weight"
        assert event.payload.normal_min == 495.0
        assert event.payload.normal_max == 505.0
        assert event.payload.target_value == 500.0

    assert fill_weight_events[0].payload.value == 500.12
    assert fill_weight_events[1].payload.value == 506.81
    assert fill_weight_events[1].payload.value > fill_weight_events[1].payload.normal_max

    quality_event = quality_events[0]
    assert quality_event.context.asset_id == "checkweigher_cw_201"
    assert quality_event.context.work_order_id == "WO-DEMO-1007"
    assert quality_event.context.batch_id == "BATCH-DEMO-1007"
    assert quality_event.payload.quality_check_type == "inline_check"
    assert quality_event.payload.measurement_name == "Final Fill Weight"
    assert quality_event.payload.result_status == "fail"
    assert quality_event.payload.severity == "high"
