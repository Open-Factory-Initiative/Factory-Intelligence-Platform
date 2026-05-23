from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

NAMESPACE_URI = "urn:open-factory-initiative:factory-intelligence-platform:demo"
DEFAULT_ENDPOINT_PATH = "/ofi/demo"
DEFAULT_SCENARIO = "fill_weight_drift_demo"
DRIFT_SCENARIO = "fill_weight_drift_demo_gradual_drift"
DEFAULT_DRIFT_ACTIVE = False
DRIFT_UPDATE_SECONDS = 1.0
DRIFT_FILL_WEIGHT_STEP = 0.45
DRIFT_NOZZLE_PRESSURE_STEP = 0.015
DRIFT_FINAL_FILL_WEIGHT_OFFSET = 0.08

DEMO_SITE_ID = "greenville_demo_site"
DEMO_AREA_ID = "packaging_area"
DEMO_LINE_ID = "line_2"
DEMO_WORK_ORDER_ID = "WO-DEMO-1007"
DEMO_BATCH_ID = "BATCH-DEMO-1007"
DEMO_PRODUCT_ID = "ofi_demo_beverage"
DEMO_PRODUCT_NAME = "OFI Demo Beverage"


DemoValueType = Literal["float", "bool", "string"]


@dataclass(frozen=True)
class OpcUaDemoNode:
    node_id: str
    browse_name: str
    tag_name: str
    value: float | bool | str
    value_type: DemoValueType
    category: Literal["process", "quality", "state", "context"]
    asset_id: str | None = None
    unit: str | None = None
    normal_min: float | None = None
    normal_max: float | None = None
    target_value: float | None = None
    description: str = ""


DEMO_CONTEXT_NODES: tuple[OpcUaDemoNode, ...] = (
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.SiteId",
        browse_name="SiteId",
        tag_name="site_id",
        value=DEMO_SITE_ID,
        value_type="string",
        category="context",
        description="Demo site identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.AreaId",
        browse_name="AreaId",
        tag_name="area_id",
        value=DEMO_AREA_ID,
        value_type="string",
        category="context",
        description="Demo production area identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.LineId",
        browse_name="LineId",
        tag_name="line_id",
        value=DEMO_LINE_ID,
        value_type="string",
        category="context",
        description="Demo line identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.WorkOrderId",
        browse_name="WorkOrderId",
        tag_name="work_order_id",
        value=DEMO_WORK_ORDER_ID,
        value_type="string",
        category="context",
        description="Demo work order identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.BatchId",
        browse_name="BatchId",
        tag_name="batch_id",
        value=DEMO_BATCH_ID,
        value_type="string",
        category="context",
        description="Demo batch identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.ProductId",
        browse_name="ProductId",
        tag_name="product_id",
        value=DEMO_PRODUCT_ID,
        value_type="string",
        category="context",
        description="Demo product identifier.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.ProductName",
        browse_name="ProductName",
        tag_name="product_name",
        value=DEMO_PRODUCT_NAME,
        value_type="string",
        category="context",
        description="Demo product name.",
    ),
)

DEMO_PROCESS_NODES: tuple[OpcUaDemoNode, ...] = (
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight",
        browse_name="FillWeight",
        tag_name="filler_f_201.fill_weight",
        value=500.12,
        value_type="float",
        category="process",
        asset_id="filler_f_201",
        unit="g",
        normal_min=495.0,
        normal_max=505.0,
        target_value=500.0,
        description="Normal-mode demo fill weight signal.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure",
        browse_name="NozzlePressure",
        tag_name="filler_f_201.filler_nozzle_pressure",
        value=2.1,
        value_type="float",
        category="process",
        asset_id="filler_f_201",
        unit="bar",
        normal_min=1.9,
        normal_max=2.4,
        target_value=2.1,
        description="Normal-mode demo filler nozzle pressure signal.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.LineSpeed",
        browse_name="LineSpeed",
        tag_name="line_2.line_speed",
        value=120.0,
        value_type="float",
        category="process",
        asset_id="line_2",
        unit="bottles_per_min",
        normal_min=115.0,
        normal_max=125.0,
        target_value=120.0,
        description="Normal-mode demo line speed signal.",
    ),
)

DEMO_QUALITY_NODES: tuple[OpcUaDemoNode, ...] = (
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.CheckweigherCW201.FinalFillWeight",
        browse_name="FinalFillWeight",
        tag_name="checkweigher_cw_201.final_fill_weight",
        value=500.2,
        value_type="float",
        category="quality",
        asset_id="checkweigher_cw_201",
        unit="g",
        normal_min=495.0,
        normal_max=505.0,
        description="Normal-mode inline quality marker for final fill weight.",
    ),
)

DEMO_STATE_NODES: tuple[OpcUaDemoNode, ...] = (
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.State.Scenario",
        browse_name="Scenario",
        tag_name="scenario",
        value=DEFAULT_SCENARIO,
        value_type="string",
        category="state",
        description="Current demo scenario name.",
    ),
    OpcUaDemoNode(
        node_id="OFI.Demo.Greenville.Packaging.Line2.State.DriftActive",
        browse_name="DriftActive",
        tag_name="drift_active",
        value=DEFAULT_DRIFT_ACTIVE,
        value_type="bool",
        category="state",
        description="Normal-mode drift flag. False at startup.",
    ),
)

DEMO_OPC_UA_NODES: tuple[OpcUaDemoNode, ...] = (
    *DEMO_CONTEXT_NODES,
    *DEMO_PROCESS_NODES,
    *DEMO_QUALITY_NODES,
    *DEMO_STATE_NODES,
)
