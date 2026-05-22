from __future__ import annotations

import argparse
import asyncio
import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass, replace

from factory_simulator.opcua_demo import (
    DEFAULT_ENDPOINT_PATH,
    DEFAULT_SCENARIO,
    DEMO_OPC_UA_NODES,
    DRIFT_FILL_WEIGHT_STEP,
    DRIFT_FINAL_FILL_WEIGHT_OFFSET,
    DRIFT_NOZZLE_PRESSURE_STEP,
    DRIFT_SCENARIO,
    DRIFT_UPDATE_SECONDS,
    NAMESPACE_URI,
    OpcUaDemoNode,
)

LOGGER = logging.getLogger("factory_simulator.opcua_server")


@dataclass(frozen=True)
class DemoOpcUaServer:
    server: object
    controller: DemoDriftController


class DemoDriftController:
    def __init__(self, variables: dict[str, object]) -> None:
        self._variables = variables
        self._lock = asyncio.Lock()
        self._drift_active = False
        self._drift_step = 0
        self._normal_values = {node.tag_name: node.value for node in DEMO_OPC_UA_NODES}

    async def start_drift(self) -> str:
        async with self._lock:
            if self._drift_active:
                LOGGER.info("StartDrift ignored because drift is already active")
                return "already_active"
            self._drift_active = True
            self._drift_step = 0
            await self._write("drift_active", True)
            await self._write("scenario", DRIFT_SCENARIO)
            LOGGER.info("StartDrift accepted; drift_active=True scenario=%s", DRIFT_SCENARIO)
            return "drift_started"

    async def reset(self) -> str:
        async with self._lock:
            self._drift_active = False
            self._drift_step = 0
            for tag_name, value in self._normal_values.items():
                await self._write(tag_name, value)
            LOGGER.info("ResetDemo completed; drift_active=False scenario=%s", DEFAULT_SCENARIO)
            return "reset_to_normal"

    async def run(self, stop_event: asyncio.Event) -> None:
        while not stop_event.is_set():
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=DRIFT_UPDATE_SECONDS)
            except TimeoutError:
                await self._tick()

    async def _tick(self) -> None:
        async with self._lock:
            if not self._drift_active:
                return
            self._drift_step += 1
            fill_weight = round(
                float(self._normal_values["filler_f_201.fill_weight"])
                + (self._drift_step * DRIFT_FILL_WEIGHT_STEP),
                3,
            )
            nozzle_pressure = round(
                float(self._normal_values["filler_f_201.filler_nozzle_pressure"])
                + (self._drift_step * DRIFT_NOZZLE_PRESSURE_STEP),
                3,
            )
            final_fill_weight = round(fill_weight + DRIFT_FINAL_FILL_WEIGHT_OFFSET, 3)

            await self._write("filler_f_201.fill_weight", fill_weight)
            await self._write("filler_f_201.filler_nozzle_pressure", nozzle_pressure)
            await self._write("checkweigher_cw_201.final_fill_weight", final_fill_weight)
            LOGGER.info(
                "drift tick step=%s fill_weight=%s nozzle_pressure=%s final_fill_weight=%s",
                self._drift_step,
                fill_weight,
                nozzle_pressure,
                final_fill_weight,
            )

    async def _write(self, tag_name: str, value: float | bool | str) -> None:
        await self._variables[tag_name].write_value(value)


def _endpoint(host: str, port: int, path: str) -> str:
    normalized_path = path if path.startswith("/") else f"/{path}"
    return f"opc.tcp://{host}:{port}{normalized_path}"


def _configured_nodes(*, scenario: str, drift_active: bool) -> tuple[OpcUaDemoNode, ...]:
    values: list[OpcUaDemoNode] = []
    for node in DEMO_OPC_UA_NODES:
        if node.tag_name == "scenario":
            values.append(replace(node, value=scenario))
        elif node.tag_name == "drift_active":
            values.append(replace(node, value=drift_active))
        else:
            values.append(node)
    return tuple(values)


async def _add_properties(variable: object, namespace_index: int, node: OpcUaDemoNode) -> None:
    if node.unit is not None:
        await variable.add_property(namespace_index, "EngineeringUnit", node.unit)
    if node.normal_min is not None:
        await variable.add_property(namespace_index, "NormalMin", node.normal_min)
    if node.normal_max is not None:
        await variable.add_property(namespace_index, "NormalMax", node.normal_max)
    if node.target_value is not None:
        await variable.add_property(namespace_index, "TargetValue", node.target_value)
    if node.asset_id is not None:
        await variable.add_property(namespace_index, "AssetId", node.asset_id)
    await variable.add_property(namespace_index, "TagName", node.tag_name)
    await variable.add_property(namespace_index, "Category", node.category)


async def build_server(
    *,
    host: str,
    port: int,
    endpoint_path: str,
    scenario: str,
):
    from asyncua import Server, ua
    from asyncua.common.methods import uamethod

    server = Server()
    await server.init()
    server.set_endpoint(_endpoint(host, port, endpoint_path))
    server.set_server_name("Factory Intelligence Platform Demo OPC UA Simulator")
    namespace_index = await server.register_namespace(NAMESPACE_URI)

    objects = server.nodes.objects
    root = await objects.add_folder(namespace_index, "OpenFactoryInitiative")
    demo = await root.add_folder(namespace_index, "Demo")
    site = await demo.add_folder(namespace_index, "GreenvilleDemoSite")
    area = await site.add_folder(namespace_index, "PackagingArea")
    line = await area.add_folder(namespace_index, "Line2")
    filler = await line.add_folder(namespace_index, "FillerF201")
    checkweigher = await line.add_folder(namespace_index, "CheckweigherCW201")
    state = await line.add_folder(
        ua.NodeId("OFI.Demo.Greenville.Packaging.Line2.State", namespace_index),
        "State",
    )
    context = await line.add_folder(namespace_index, "Context")

    parents = {
        "context": context,
        "state": state,
        "quality": checkweigher,
        "process": line,
    }
    process_asset_parents = {
        "filler_f_201": filler,
        "line_2": line,
    }

    variables: dict[str, object] = {}
    for node in _configured_nodes(scenario=scenario, drift_active=False):
        parent = process_asset_parents.get(node.asset_id, parents[node.category])
        variable = await parent.add_variable(
            ua.NodeId(node.node_id, namespace_index),
            node.browse_name,
            node.value,
        )
        variables[node.tag_name] = variable
        await _add_properties(variable, namespace_index, node)
        LOGGER.info(
            "exposed demo OPC UA node node_id=ns=%s;s=%s tag_name=%s value=%r",
            namespace_index,
            node.node_id,
            node.tag_name,
            node.value,
        )

    controller = DemoDriftController(variables)

    @uamethod
    async def start_drift(parent) -> str:
        return await controller.start_drift()

    @uamethod
    async def reset_demo(parent) -> str:
        return await controller.reset()

    await state.add_method(
        ua.NodeId("OFI.Demo.Greenville.Packaging.Line2.State.StartDrift", namespace_index),
        "StartDrift",
        start_drift,
        [],
        [ua.VariantType.String],
    )
    await state.add_method(
        ua.NodeId("OFI.Demo.Greenville.Packaging.Line2.State.ResetDemo", namespace_index),
        "ResetDemo",
        reset_demo,
        [],
        [ua.VariantType.String],
    )
    LOGGER.info(
        "exposed demo OPC UA controls start_drift=ns=%s;s=%s reset=ns=%s;s=%s",
        namespace_index,
        "OFI.Demo.Greenville.Packaging.Line2.State.StartDrift",
        namespace_index,
        "OFI.Demo.Greenville.Packaging.Line2.State.ResetDemo",
    )

    return DemoOpcUaServer(server=server, controller=controller)


async def run_server(
    *,
    host: str = "0.0.0.0",
    port: int = 4840,
    endpoint_path: str = DEFAULT_ENDPOINT_PATH,
    scenario: str = DEFAULT_SCENARIO,
    ready_event: asyncio.Event | None = None,
    stop_event: asyncio.Event | None = None,
) -> None:
    endpoint = _endpoint(host, port, endpoint_path)
    LOGGER.warning(
        "OPC UA demo simulator is simulator-backed demo infrastructure, "
        "not a production OPC UA connector."
    )
    LOGGER.info(
        "starting OPC UA demo simulator endpoint=%s namespace_uri=%s scenario=%s",
        endpoint,
        NAMESPACE_URI,
        scenario,
    )
    demo_server = await build_server(
        host=host,
        port=port,
        endpoint_path=endpoint_path,
        scenario=scenario,
    )
    server = demo_server.server

    async with server:
        LOGGER.info("OPC UA demo simulator listening endpoint=%s", endpoint)
        if ready_event is not None:
            ready_event.set()
        if stop_event is None:
            stop_event = asyncio.Event()
        controller_task = asyncio.create_task(demo_server.controller.run(stop_event))
        try:
            await stop_event.wait()
        finally:
            await asyncio.wait_for(controller_task, timeout=5)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the demo OPC UA simulator server.")
    parser.add_argument("--host", default=os.getenv("OPCUA_DEMO_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("OPCUA_DEMO_PORT", "4840")))
    parser.add_argument(
        "--endpoint-path",
        default=os.getenv("OPCUA_DEMO_ENDPOINT_PATH", DEFAULT_ENDPOINT_PATH),
    )
    parser.add_argument("--scenario", default=os.getenv("OPCUA_DEMO_SCENARIO", DEFAULT_SCENARIO))
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        asyncio.run(
            run_server(
                host=args.host,
                port=args.port,
                endpoint_path=args.endpoint_path,
                scenario=args.scenario,
            )
        )
    except KeyboardInterrupt:
        LOGGER.info("OPC UA demo simulator stopped")


if __name__ == "__main__":
    main()
