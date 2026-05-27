from __future__ import annotations

import asyncio
import logging
import socket
from collections.abc import Iterator
from pathlib import Path

import pytest
from factory_simulator.opcua_demo import (
    DEFAULT_SCENARIO,
    DEMO_OPC_UA_NODES,
    DRIFT_SCENARIO,
    NAMESPACE_URI,
)
from factory_simulator.opcua_server import run_server

REPO_ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = REPO_ROOT / "infra" / "docker" / "docker-compose.yml"
DOCKERFILE = REPO_ROOT / "infra" / "docker" / "opcua-simulator.Dockerfile"
SIMULATOR_README = REPO_ROOT / "services" / "simulator" / "README.md"
NAMESPACE_DOC = REPO_ROOT / "docs" / "demo" / "OPC_UA_DEMO_NAMESPACE.md"


def _free_port() -> Iterator[int]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        yield sock.getsockname()[1]


def _node_ids() -> set[str]:
    return {node.node_id for node in DEMO_OPC_UA_NODES}


def test_opcua_demo_metadata_covers_required_normal_mode_namespace() -> None:
    node_ids = _node_ids()
    tag_names = {node.tag_name for node in DEMO_OPC_UA_NODES}
    values = {node.tag_name: node.value for node in DEMO_OPC_UA_NODES}

    assert NAMESPACE_URI == "urn:open-factory-initiative:factory-intelligence-platform:demo"
    assert "OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight" in node_ids
    assert "OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure" in node_ids
    assert "OFI.Demo.Greenville.Packaging.Line2.LineSpeed" in node_ids
    assert "OFI.Demo.Greenville.Packaging.Line2.CheckweigherCW201.FinalFillWeight" in node_ids
    assert "OFI.Demo.Greenville.Packaging.Line2.State.Scenario" in node_ids
    assert "OFI.Demo.Greenville.Packaging.Line2.State.DriftActive" in node_ids

    assert {
        "filler_f_201.fill_weight",
        "filler_f_201.filler_nozzle_pressure",
        "line_2.line_speed",
        "checkweigher_cw_201.final_fill_weight",
        "scenario",
        "drift_active",
    }.issubset(tag_names)
    assert values["filler_f_201.fill_weight"] == 500.12
    assert values["filler_f_201.filler_nozzle_pressure"] == 2.1
    assert values["line_2.line_speed"] == 120.0
    assert values["scenario"] == DEFAULT_SCENARIO
    assert values["drift_active"] is False


def test_opcua_demo_compose_service_is_documented_and_demo_scoped() -> None:
    compose = COMPOSE_FILE.read_text(encoding="utf-8")
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    readme = SIMULATOR_README.read_text(encoding="utf-8")
    namespace_doc = NAMESPACE_DOC.read_text(encoding="utf-8")

    required_terms = [
        "opcua-simulator",
        "infra/docker/opcua-simulator.Dockerfile",
        "4840:4840",
        "OPCUA_DEMO_SCENARIO: fill_weight_drift_demo",
    ]
    for term in required_terms:
        assert term in compose

    assert '"python", "-m", "factory_simulator.opcua_server"' in dockerfile
    assert "no longer the default Factory Intelligence Platform" in readme
    assert "runtime source" in readme
    assert "legacy tests" in readme
    assert "docs/DEMO_RUNBOOK.md" in readme
    assert "not a" in readme
    assert "production OPC-UA connector" in readme

    for term in [
        "Demo-Factory OPC-UA Fixture Notes",
        "read-only adapters",
        "opc.tcp://localhost:4840/ofi/demo",
        "FIP does not write OPC-UA nodes",
    ]:
        assert term in namespace_doc


def test_opcua_demo_server_serves_normal_mode_values(caplog: pytest.LogCaptureFixture) -> None:
    pytest.importorskip("asyncua")
    caplog.set_level(logging.INFO, logger="factory_simulator.opcua_server")

    async def exercise_server() -> None:
        from asyncua import Client

        port = next(_free_port())
        ready = asyncio.Event()
        stop = asyncio.Event()
        task = asyncio.create_task(
            run_server(
                host="127.0.0.1",
                port=port,
                endpoint_path="/ofi/demo-test",
                ready_event=ready,
                stop_event=stop,
            )
        )

        try:
            await asyncio.wait_for(ready.wait(), timeout=5)
            async with Client(f"opc.tcp://127.0.0.1:{port}/ofi/demo-test") as client:
                values = {
                    "fill_weight": await client.get_node(
                        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight"
                    ).read_value(),
                    "nozzle_pressure": await client.get_node(
                        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure"
                    ).read_value(),
                    "line_speed": await client.get_node(
                        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.LineSpeed"
                    ).read_value(),
                    "scenario": await client.get_node(
                        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.Scenario"
                    ).read_value(),
                    "drift_active": await client.get_node(
                        "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.DriftActive"
                    ).read_value(),
                }
        finally:
            stop.set()
            await asyncio.wait_for(task, timeout=5)

        assert values == {
            "fill_weight": 500.12,
            "nozzle_pressure": 2.1,
            "line_speed": 120.0,
            "scenario": DEFAULT_SCENARIO,
            "drift_active": False,
        }

    asyncio.run(exercise_server())
    assert "legacy local fixture infrastructure" in caplog.text
    assert "OPC UA demo simulator listening endpoint=opc.tcp://127.0.0.1:" in caplog.text
    assert "scenario=fill_weight_drift_demo" in caplog.text


def test_opcua_demo_server_start_drift_is_idempotent_and_reset_returns_to_normal() -> None:
    pytest.importorskip("asyncua")

    async def exercise_server() -> None:
        from asyncua import Client, ua

        port = next(_free_port())
        ready = asyncio.Event()
        stop = asyncio.Event()
        task = asyncio.create_task(
            run_server(
                host="127.0.0.1",
                port=port,
                endpoint_path="/ofi/demo-drift-test",
                ready_event=ready,
                stop_event=stop,
            )
        )

        fill_weight_node = (
            "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.FillWeight"
        )
        pressure_node = (
            "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.FillerF201.NozzlePressure"
        )
        quality_node = (
            "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.CheckweigherCW201.FinalFillWeight"
        )
        scenario_node = "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.Scenario"
        drift_active_node = "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State.DriftActive"
        state_node_id = "ns=2;s=OFI.Demo.Greenville.Packaging.Line2.State"

        try:
            await asyncio.wait_for(ready.wait(), timeout=5)
            async with Client(f"opc.tcp://127.0.0.1:{port}/ofi/demo-drift-test") as client:
                assert await client.get_node(fill_weight_node).read_value() == 500.12
                assert await client.get_node(drift_active_node).read_value() is False
                assert await client.get_node(scenario_node).read_value() == DEFAULT_SCENARIO

                state_node = client.get_node(state_node_id)
                assert (
                    await state_node.call_method(
                        ua.NodeId(
                            "OFI.Demo.Greenville.Packaging.Line2.State.StartDrift",
                            2,
                        )
                    )
                    == "drift_started"
                )
                assert (
                    await state_node.call_method(
                        ua.NodeId(
                            "OFI.Demo.Greenville.Packaging.Line2.State.StartDrift",
                            2,
                        )
                    )
                    == "already_active"
                )
                assert await client.get_node(drift_active_node).read_value() is True
                assert await client.get_node(scenario_node).read_value() == DRIFT_SCENARIO

                await asyncio.sleep(2.2)
                drift_fill_weight = await client.get_node(fill_weight_node).read_value()
                drift_pressure = await client.get_node(pressure_node).read_value()
                drift_quality = await client.get_node(quality_node).read_value()

                assert drift_fill_weight > 500.12
                assert drift_pressure > 2.1
                assert drift_quality > 500.2

                assert (
                    await state_node.call_method(
                        ua.NodeId(
                            "OFI.Demo.Greenville.Packaging.Line2.State.ResetDemo",
                            2,
                        )
                    )
                    == "reset_to_normal"
                )
                assert await client.get_node(fill_weight_node).read_value() == 500.12
                assert await client.get_node(pressure_node).read_value() == 2.1
                assert await client.get_node(quality_node).read_value() == 500.2
                assert await client.get_node(drift_active_node).read_value() is False
                assert await client.get_node(scenario_node).read_value() == DEFAULT_SCENARIO
        finally:
            stop.set()
            await asyncio.wait_for(task, timeout=5)

    asyncio.run(exercise_server())
