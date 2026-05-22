from __future__ import annotations

import argparse
import asyncio
import logging
import os
from collections.abc import Sequence
from dataclasses import replace

from factory_simulator.opcua_demo import (
    DEFAULT_DRIFT_ACTIVE,
    DEFAULT_ENDPOINT_PATH,
    DEFAULT_SCENARIO,
    DEMO_OPC_UA_NODES,
    NAMESPACE_URI,
    OpcUaDemoNode,
)

LOGGER = logging.getLogger("factory_simulator.opcua_server")


def _bool_from_env(value: str | None, *, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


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
    drift_active: bool,
):
    from asyncua import Server, ua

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
    state = await line.add_folder(namespace_index, "State")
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

    for node in _configured_nodes(scenario=scenario, drift_active=drift_active):
        parent = process_asset_parents.get(node.asset_id, parents[node.category])
        variable = await parent.add_variable(
            ua.NodeId(node.node_id, namespace_index),
            node.browse_name,
            node.value,
        )
        await _add_properties(variable, namespace_index, node)
        LOGGER.info(
            "exposed demo OPC UA node node_id=ns=%s;s=%s tag_name=%s value=%r",
            namespace_index,
            node.node_id,
            node.tag_name,
            node.value,
        )

    return server


async def run_server(
    *,
    host: str = "0.0.0.0",
    port: int = 4840,
    endpoint_path: str = DEFAULT_ENDPOINT_PATH,
    scenario: str = DEFAULT_SCENARIO,
    drift_active: bool = DEFAULT_DRIFT_ACTIVE,
    ready_event: asyncio.Event | None = None,
    stop_event: asyncio.Event | None = None,
) -> None:
    endpoint = _endpoint(host, port, endpoint_path)
    LOGGER.warning(
        "OPC UA demo simulator is simulator-backed demo infrastructure, "
        "not a production OPC UA connector."
    )
    LOGGER.info(
        "starting OPC UA demo simulator endpoint=%s namespace_uri=%s scenario=%s "
        "drift_active=%s",
        endpoint,
        NAMESPACE_URI,
        scenario,
        drift_active,
    )
    server = await build_server(
        host=host,
        port=port,
        endpoint_path=endpoint_path,
        scenario=scenario,
        drift_active=drift_active,
    )

    async with server:
        LOGGER.info("OPC UA demo simulator listening endpoint=%s", endpoint)
        if ready_event is not None:
            ready_event.set()
        if stop_event is None:
            stop_event = asyncio.Event()
        await stop_event.wait()


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the demo OPC UA simulator server.")
    parser.add_argument("--host", default=os.getenv("OPCUA_DEMO_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("OPCUA_DEMO_PORT", "4840")))
    parser.add_argument(
        "--endpoint-path",
        default=os.getenv("OPCUA_DEMO_ENDPOINT_PATH", DEFAULT_ENDPOINT_PATH),
    )
    parser.add_argument("--scenario", default=os.getenv("OPCUA_DEMO_SCENARIO", DEFAULT_SCENARIO))
    parser.add_argument(
        "--drift-active",
        action="store_true",
        default=_bool_from_env(os.getenv("OPCUA_DEMO_DRIFT_ACTIVE"), default=False),
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        asyncio.run(
            run_server(
                host=args.host,
                port=args.port,
                endpoint_path=args.endpoint_path,
                scenario=args.scenario,
                drift_active=args.drift_active,
            )
        )
    except KeyboardInterrupt:
        LOGGER.info("OPC UA demo simulator stopped")


if __name__ == "__main__":
    main()
