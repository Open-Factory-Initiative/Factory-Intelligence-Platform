from __future__ import annotations

import asyncio
import json
import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest
from factory_events import ProtocolConnectionProfile, validate_connection_profile
from factory_ingestion.opcua_read_only_adapter import (
    OpcUaAdapterRunResult,
    OpcUaConfiguredNodeReadError,
    OpcUaEventContextDefaults,
    OpcUaNodeValue,
    OpcUaReadOnlyAdapterError,
    OpcUaServerUnavailableError,
    build_process_measurement_event,
    load_enabled_opcua_profiles,
    run_opcua_read_only_adapter,
)
from factory_ingestion.storage import JsonlEventStore
from factory_simulator.opcua_demo import (
    DEMO_AREA_ID,
    DEMO_LINE_ID,
    DEMO_OPC_UA_NODES,
    DEMO_SITE_ID,
)
from factory_simulator.opcua_server import run_server

REPO_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"


class RecordingOpcUaReader:
    def __init__(
        self,
        values: dict[str, float],
        *,
        failure: Exception | None = None,
    ) -> None:
        self.values = values
        self.failure = failure
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    async def read_configured_nodes(
        self,
        profile: ProtocolConnectionProfile,
    ) -> list[OpcUaNodeValue]:
        assert profile.opcua is not None
        node_ids = tuple(profile.opcua.node_ids)
        self.calls.append((profile.endpoint, node_ids))
        if self.failure is not None:
            raise self.failure
        return [
            OpcUaNodeValue(node_id=node_id, value=self.values[node_id])
            for node_id in profile.opcua.node_ids
        ]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _load_fixture(name: str) -> dict[str, object]:
    return json.loads((PROFILE_FIXTURES / name).read_text(encoding="utf-8"))


def _opcua_profile_data(**updates: object) -> dict[str, object]:
    profile = _load_fixture("opcua_connection_profile.json")
    profile.update(updates)
    return profile


def _write_profiles(path: Path, profiles: list[dict[str, object]]) -> None:
    path.write_text(json.dumps(profiles), encoding="utf-8")


def test_load_enabled_opcua_profiles_reads_only_enabled_opcua_profiles(tmp_path: Path) -> None:
    store_path = tmp_path / "connection_profiles.json"
    disabled_opcua = _opcua_profile_data(id="disabled-opcua", enabled=False)
    enabled_mqtt = _load_fixture("mqtt_connection_profile.json")
    enabled_opcua = _opcua_profile_data(id="enabled-opcua")
    _write_profiles(store_path, [disabled_opcua, enabled_mqtt, enabled_opcua])

    profiles = load_enabled_opcua_profiles(store_path)

    assert [profile.id for profile in profiles] == ["enabled-opcua"]
    assert profiles[0].protocol == "opcua"


def test_read_only_adapter_reads_configured_nodes_and_emits_factory_events(
    tmp_path: Path,
) -> None:
    node_ids = [
        "ns=2;s=Packaging.Line1.Filler1.FillWeight",
        "ns=2;s=Packaging.Line1.Filler1.Temperature",
    ]
    profile = _opcua_profile_data(
        endpoint="opc.tcp://operator:secret-password@127.0.0.1:4840/ofi/demo",
        opcua={**_load_fixture("opcua_connection_profile.json")["opcua"], "node_ids": node_ids},
    )
    profile_store_path = tmp_path / "connection_profiles.json"
    disabled_opcua = _opcua_profile_data(id="disabled-opcua", enabled=False)
    enabled_mqtt = _load_fixture("mqtt_connection_profile.json")
    _write_profiles(profile_store_path, [disabled_opcua, enabled_mqtt, profile])
    events_store = JsonlEventStore(tmp_path / "events.jsonl")
    reader = RecordingOpcUaReader(
        {
            "ns=2;s=Packaging.Line1.Filler1.FillWeight": 501.2,
            "ns=2;s=Packaging.Line1.Filler1.Temperature": 72.4,
        }
    )

    result = asyncio.run(
        run_opcua_read_only_adapter(
            profile_store_path=profile_store_path,
            events_store=events_store,
            reader=reader,
            context_defaults=OpcUaEventContextDefaults(
                site_id="site_demo",
                area_id="area_packaging",
                line_id="line_1",
                asset_id="asset_filler_1",
                unit="engineering_unit",
                simulated=True,
            ),
            poll_index=7,
            timestamp=datetime(2026, 5, 24, 14, 0, tzinfo=UTC),
        )
    )

    assert result == OpcUaAdapterRunResult(
        profiles_read=1,
        nodes_read=2,
        emitted_events=2,
        events_store_path=events_store.path,
    )
    assert reader.calls == [(str(profile["endpoint"]), tuple(node_ids))]
    stored_events = events_store.list_events()
    assert len(stored_events) == 2
    assert {event.event_type for event in stored_events} == {"process.measurement.recorded"}
    assert {event.source.adapter for event in stored_events} == {"opcua-read-only-adapter"}
    assert {
        event.source.source_event_id for event in stored_events
    } == {
        f"opcua:{profile['id']}:{node_ids[0]}:poll:0007",
        f"opcua:{profile['id']}:{node_ids[1]}:poll:0007",
    }
    assert {event.payload.tag_name for event in stored_events} == set(node_ids)
    assert {event.context.site_id for event in stored_events} == {"site_demo"}
    assert {event.metadata.simulated for event in stored_events} == {True}
    serialized = json.dumps([event.model_dump(mode="json") for event in stored_events])
    assert "secret-password" not in serialized


def test_process_measurement_event_captures_node_id_and_source_metadata() -> None:
    profile = validate_connection_profile(_opcua_profile_data())

    event = build_process_measurement_event(
        profile,
        OpcUaNodeValue(node_id="ns=2;s=Line1.Filler1.FillWeight", value=500.8),
        poll_index=3,
        timestamp=datetime(2026, 5, 24, 14, 30, tzinfo=UTC),
        context_defaults=OpcUaEventContextDefaults(
            site_id="site",
            area_id="area",
            line_id="line",
            unit="g",
        ),
    )

    assert event.event_id == "evt_opcua_conn_opcua_filler_1_line1_filler1_fillweight_0003"
    assert event.source.system == "opcua:conn_opcua_filler_1"
    assert event.source.adapter == "opcua-read-only-adapter"
    assert event.source.source_event_id == (
        "opcua:conn_opcua_filler_1:ns=2;s=Line1.Filler1.FillWeight:poll:0003"
    )
    assert event.payload.signal_id == "line1_filler1_fillweight"
    assert event.payload.tag_name == "ns=2;s=Line1.Filler1.FillWeight"
    assert event.payload.value == 500.8
    assert event.payload.unit == "g"


def test_adapter_reports_unavailable_server_with_profile_and_endpoint(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    profile = _opcua_profile_data(
        endpoint="opc.tcp://operator:secret-password@unavailable.local:4840/ofi"
    )
    _write_profiles(profile_store_path, [profile])
    reader = RecordingOpcUaReader(
        {},
        failure=OpcUaServerUnavailableError(
            "unable to connect to OPC-UA endpoint opc.tcp://<redacted>@unavailable.local:4840/ofi "
            "for profile conn_opcua_filler_1"
        ),
    )

    with pytest.raises(OpcUaReadOnlyAdapterError) as exc_info:
        asyncio.run(
            run_opcua_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                reader=reader,
            )
        )

    assert "unable to connect to OPC-UA endpoint" in str(exc_info.value)
    assert "conn_opcua_filler_1" in str(exc_info.value)
    assert "secret-password" not in str(exc_info.value)


def test_adapter_reports_bad_configured_node_without_browsing(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    bad_node = "ns=2;s=Missing.Node"
    profile = _opcua_profile_data(
        opcua={**_load_fixture("opcua_connection_profile.json")["opcua"], "node_ids": [bad_node]}
    )
    _write_profiles(profile_store_path, [profile])
    reader = RecordingOpcUaReader(
        {},
        failure=OpcUaConfiguredNodeReadError(
            f"failed to read configured OPC-UA node {bad_node} for profile conn_opcua_filler_1"
        ),
    )

    with pytest.raises(OpcUaConfiguredNodeReadError) as exc_info:
        asyncio.run(
            run_opcua_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                reader=reader,
            )
        )

    assert bad_node in str(exc_info.value)
    assert "configured OPC-UA node" in str(exc_info.value)


def test_adapter_rejects_nonnumeric_node_value_clearly() -> None:
    profile = validate_connection_profile(_opcua_profile_data())

    with pytest.raises(OpcUaConfiguredNodeReadError) as exc_info:
        build_process_measurement_event(
            profile,
            OpcUaNodeValue(node_id="ns=2;s=Line1.State", value=True),
            poll_index=0,
            timestamp=datetime(2026, 5, 24, 14, 30, tzinfo=UTC),
        )

    assert "nonnumeric value" in str(exc_info.value)


def test_read_only_adapter_reads_local_demo_opcua_server(tmp_path: Path) -> None:
    pytest.importorskip("asyncua")

    async def exercise_adapter() -> None:
        port = _free_port()
        ready = asyncio.Event()
        stop = asyncio.Event()
        server_task = asyncio.create_task(
            run_server(
                host="127.0.0.1",
                port=port,
                endpoint_path="/ofi/adapter-test",
                ready_event=ready,
                stop_event=stop,
            )
        )
        node_ids = [
            f"ns=2;s={node.node_id}"
            for node in DEMO_OPC_UA_NODES
            if node.node_id.endswith("FillWeight")
        ][:1]
        profile = _opcua_profile_data(
            endpoint=f"opc.tcp://127.0.0.1:{port}/ofi/adapter-test",
            opcua={
                **_load_fixture("opcua_connection_profile.json")["opcua"],
                "node_ids": node_ids,
                "security_mode": "none",
                "security_policy": None,
                "auth_secret_ref": None,
                "client_certificate_ref": None,
                "trusted_server_certificate_ref": None,
            },
        )
        profile_store_path = tmp_path / "connection_profiles.json"
        _write_profiles(profile_store_path, [profile])
        events_store = JsonlEventStore(tmp_path / "events.jsonl")

        try:
            await asyncio.wait_for(ready.wait(), timeout=5)
            result = await run_opcua_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=events_store,
                context_defaults=OpcUaEventContextDefaults(
                    site_id=DEMO_SITE_ID,
                    area_id=DEMO_AREA_ID,
                    line_id=DEMO_LINE_ID,
                    asset_id="filler_f_201",
                    unit="g",
                    simulated=True,
                ),
                poll_index=1,
                timestamp=datetime(2026, 5, 24, 15, 0, tzinfo=UTC),
            )
        finally:
            stop.set()
            await asyncio.wait_for(server_task, timeout=5)

        assert result.profiles_read == 1
        assert result.nodes_read == 1
        assert result.emitted_events == 1
        stored_events = events_store.list_events()
        assert len(stored_events) == 1
        event = stored_events[0]
        assert event.payload.tag_name == node_ids[0]
        assert event.payload.value == 500.12
        assert event.source.source_event_id == (
            f"opcua:conn_opcua_filler_1:{node_ids[0]}:poll:0001"
        )
        assert event.context.site_id == DEMO_SITE_ID

    asyncio.run(exercise_adapter())
