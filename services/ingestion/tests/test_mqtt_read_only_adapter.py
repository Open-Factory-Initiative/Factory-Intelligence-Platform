from __future__ import annotations

import asyncio
import json
import sys
import types
from datetime import UTC, datetime
from pathlib import Path

import pytest
from factory_events import ProtocolConnectionProfile
from factory_ingestion.mqtt_read_only_adapter import (
    MqttAdapterRunResult,
    MqttBrokerUnavailableError,
    MqttEventContextDefaults,
    MqttMalformedPayloadError,
    MqttMessage,
    MqttReadOnlyAdapterError,
    MqttUnmappedTopicError,
    PahoMqttMessageSource,
    build_events_from_sparkplug_json,
    load_enabled_mqtt_profiles,
    run_mqtt_read_only_adapter,
    topic_matches_filter,
)
from factory_ingestion.storage import JsonlEventStore

REPO_ROOT = Path(__file__).resolve().parents[3]
PROFILE_FIXTURES = REPO_ROOT / "packages" / "test-fixtures" / "valid-connection-profiles"


class RecordingMqttMessageSource:
    def __init__(
        self,
        messages: list[MqttMessage],
        *,
        failure: Exception | None = None,
    ) -> None:
        self.messages = messages
        self.failure = failure
        self.calls: list[dict[str, object]] = []

    async def read_configured_messages(
        self,
        profile: ProtocolConnectionProfile,
    ) -> list[MqttMessage]:
        assert profile.mqtt is not None
        self.calls.append(
            {
                "endpoint": profile.endpoint,
                "client_id": profile.mqtt.client_id,
                "topic_filters": tuple(profile.mqtt.topic_filters),
                "qos": profile.mqtt.qos,
                "use_tls": profile.mqtt.use_tls,
                "auth_secret_ref": profile.mqtt.auth_secret_ref.ref
                if profile.mqtt.auth_secret_ref
                else None,
                "ca_certificate_ref": profile.mqtt.ca_certificate_ref.ref
                if profile.mqtt.ca_certificate_ref
                else None,
                "client_certificate_ref": profile.mqtt.client_certificate_ref.ref
                if profile.mqtt.client_certificate_ref
                else None,
            }
        )
        if self.failure is not None:
            raise self.failure
        return self.messages


def _load_fixture(name: str) -> dict[str, object]:
    return json.loads((PROFILE_FIXTURES / name).read_text(encoding="utf-8"))


def _mqtt_profile_data(**updates: object) -> dict[str, object]:
    profile = _load_fixture("mqtt_connection_profile.json")
    profile.update(updates)
    return profile


def _write_profiles(path: Path, profiles: list[dict[str, object]]) -> None:
    path.write_text(json.dumps(profiles), encoding="utf-8")


def _sparkplug_payload() -> str:
    return json.dumps(
        {
            "timestamp": 1_797_000_000_000,
            "context": {
                "site_id": "site_demo",
                "area_id": "area_packaging",
                "line_id": "line_1",
                "work_order_id": "wo_1001",
            },
            "metrics": [
                {
                    "name": "filler_f_201.fill_weight",
                    "value": 501.4,
                    "unit": "g",
                    "quality": "good",
                    "context": {"asset_id": "filler_f_201"},
                },
                {
                    "name": "filler_f_201.nozzle_pressure",
                    "value": 2.2,
                    "unit": "bar",
                    "quality": "uncertain",
                    "context": {"asset_id": "filler_f_201"},
                },
            ],
        }
    )


def test_load_enabled_mqtt_profiles_reads_only_enabled_mqtt_profiles(tmp_path: Path) -> None:
    store_path = tmp_path / "connection_profiles.json"
    disabled_mqtt = _mqtt_profile_data(id="disabled-mqtt", enabled=False)
    enabled_opcua = _load_fixture("opcua_connection_profile.json")
    enabled_mqtt = _mqtt_profile_data(id="enabled-mqtt")
    _write_profiles(store_path, [disabled_mqtt, enabled_opcua, enabled_mqtt])

    profiles = load_enabled_mqtt_profiles(store_path)

    assert [profile.id for profile in profiles] == ["enabled-mqtt"]
    assert profiles[0].protocol == "mqtt"


def test_topic_matches_mqtt_wildcards() -> None:
    assert topic_matches_filter(
        "ofi/site_demo/packaging/line_1/filler_f_201/telemetry",
        "ofi/site_demo/packaging/line_1/+/telemetry",
    )
    assert topic_matches_filter(
        "spBv1.0/OFI/DDATA/Line1/Filler",
        "spBv1.0/OFI/DDATA/#",
    )
    assert not topic_matches_filter(
        "ofi/site_demo/packaging/line_2/filler_f_201/telemetry",
        "ofi/site_demo/packaging/line_1/+/telemetry",
    )


def test_mqtt_adapter_reads_profiles_and_maps_sparkplug_json_events(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    profile = _mqtt_profile_data(
        endpoint="mqtts://operator:secret-password@broker.local:8883",
        mqtt={
            **_load_fixture("mqtt_connection_profile.json")["mqtt"],
            "topic_filters": ["spBv1.0/OFI/DDATA/#"],
        },
    )
    disabled_mqtt = _mqtt_profile_data(id="disabled-mqtt", enabled=False)
    enabled_opcua = _load_fixture("opcua_connection_profile.json")
    _write_profiles(profile_store_path, [disabled_mqtt, enabled_opcua, profile])
    events_store = JsonlEventStore(tmp_path / "events.jsonl")
    source = RecordingMqttMessageSource(
        [
            MqttMessage(
                topic="spBv1.0/OFI/DDATA/Line1/Filler",
                payload=_sparkplug_payload(),
                qos=1,
            )
        ]
    )

    result = asyncio.run(
        run_mqtt_read_only_adapter(
            profile_store_path=profile_store_path,
            events_store=events_store,
            message_source=source,
            context_defaults=MqttEventContextDefaults(
                site_id="fallback_site",
                area_id="fallback_area",
                line_id="fallback_line",
                simulated=True,
            ),
            poll_index=5,
            timestamp=datetime(2026, 5, 25, 10, 0, tzinfo=UTC),
        )
    )

    assert result == MqttAdapterRunResult(
        profiles_read=1,
        messages_read=1,
        emitted_events=2,
        events_store_path=events_store.path,
    )
    assert source.calls == [
        {
            "endpoint": "mqtts://operator:secret-password@broker.local:8883",
            "client_id": "ofi-fip-packaging-readonly",
            "topic_filters": ("spBv1.0/OFI/DDATA/#",),
            "qos": 1,
            "use_tls": True,
            "auth_secret_ref": "local/mqtt/packaging/client-auth",
            "ca_certificate_ref": "local/mqtt/packaging/ca-cert",
            "client_certificate_ref": "local/mqtt/packaging/client-cert",
        }
    ]

    stored_events = events_store.list_events()
    assert len(stored_events) == 2
    assert {event.event_type for event in stored_events} == {"process.measurement.recorded"}
    assert {event.source.adapter for event in stored_events} == {"mqtt-read-only-adapter"}
    assert {event.source.system for event in stored_events} == {"mqtt:conn_mqtt_packaging_uns"}
    assert {
        event.source.source_event_id for event in stored_events
    } == {
        "mqtt:conn_mqtt_packaging_uns:spBv1.0/OFI/DDATA/Line1/Filler:"
        "filler_f_201.fill_weight:poll:0005",
        "mqtt:conn_mqtt_packaging_uns:spBv1.0/OFI/DDATA/Line1/Filler:"
        "filler_f_201.nozzle_pressure:poll:0005",
    }
    assert {event.payload.tag_name for event in stored_events} == {
        "spBv1.0/OFI/DDATA/Line1/Filler:filler_f_201.fill_weight",
        "spBv1.0/OFI/DDATA/Line1/Filler:filler_f_201.nozzle_pressure",
    }
    assert {event.context.site_id for event in stored_events} == {"site_demo"}
    assert {event.context.asset_id for event in stored_events} == {"filler_f_201"}
    assert {event.metadata.simulated for event in stored_events} == {True}
    serialized = json.dumps([event.model_dump(mode="json") for event in stored_events])
    assert "secret-password" not in serialized


def test_sparkplug_mapping_uses_defaults_when_payload_context_is_absent() -> None:
    profile = ProtocolConnectionProfile.model_validate(_mqtt_profile_data())
    message = MqttMessage(
        topic="ofi/site_demo/packaging/line_1/filler_f_201/telemetry",
        payload=json.dumps(
            {
                "metrics": [
                    {
                        "name": "FillWeight",
                        "signal_id": "fill_weight",
                        "signal_name": "Fill Weight",
                        "value": 500.9,
                    }
                ]
            }
        ),
    )

    events = build_events_from_sparkplug_json(
        profile,
        message,
        poll_index=2,
        timestamp=datetime(2026, 5, 25, 11, 0, tzinfo=UTC),
        context_defaults=MqttEventContextDefaults(
            site_id="site_default",
            area_id="area_default",
            line_id="line_default",
            asset_id="asset_default",
            unit="g",
        ),
    )

    assert len(events) == 1
    event = events[0]
    assert event.event_id == (
        "evt_mqtt_conn_mqtt_packaging_uns_"
        "ofi_site_demo_packaging_line_1_filler_f_201_telemetry_fill_weight_0002_00"
    )
    assert event.context.site_id == "site_default"
    assert event.context.asset_id == "asset_default"
    assert event.payload.signal_id == "fill_weight"
    assert event.payload.signal_name == "Fill Weight"
    assert event.payload.unit == "g"
    assert event.payload.value == 500.9


def test_mqtt_adapter_reports_unmapped_topic_clearly(tmp_path: Path) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    _write_profiles(profile_store_path, [_mqtt_profile_data()])
    source = RecordingMqttMessageSource(
        [MqttMessage(topic="unmapped/topic", payload=_sparkplug_payload())]
    )

    with pytest.raises(MqttUnmappedTopicError) as exc_info:
        asyncio.run(
            run_mqtt_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                message_source=source,
            )
        )

    assert "unmapped/topic" in str(exc_info.value)
    assert "configured topic filters" in str(exc_info.value)


@pytest.mark.parametrize(
    "payload",
    [
        "{bad-json",
        json.dumps({"metrics": []}),
        json.dumps({"metrics": [{"name": "fill_weight", "value": "bad"}]}),
        json.dumps({"metrics": [{"name": "fill_weight", "value": 1.2, "quality": "offline"}]}),
    ],
)
def test_mqtt_adapter_reports_malformed_payload_clearly(
    tmp_path: Path,
    payload: str,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    profile = _mqtt_profile_data(
        mqtt={
            **_load_fixture("mqtt_connection_profile.json")["mqtt"],
            "topic_filters": ["spBv1.0/OFI/DDATA/#"],
        }
    )
    _write_profiles(profile_store_path, [profile])
    source = RecordingMqttMessageSource(
        [MqttMessage(topic="spBv1.0/OFI/DDATA/Line1/Filler", payload=payload)]
    )

    with pytest.raises(MqttMalformedPayloadError) as exc_info:
        asyncio.run(
            run_mqtt_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                message_source=source,
            )
        )

    assert "MQTT" in str(exc_info.value)


def test_mqtt_adapter_reports_broker_unavailable_with_redacted_endpoint(
    tmp_path: Path,
) -> None:
    profile_store_path = tmp_path / "connection_profiles.json"
    profile = _mqtt_profile_data(endpoint="mqtts://operator:secret-password@offline.local:8883")
    _write_profiles(profile_store_path, [profile])
    source = RecordingMqttMessageSource([], failure=ConnectionError("connection refused"))

    with pytest.raises(MqttReadOnlyAdapterError) as exc_info:
        asyncio.run(
            run_mqtt_read_only_adapter(
                profile_store_path=profile_store_path,
                events_store=JsonlEventStore(tmp_path / "events.jsonl"),
                message_source=source,
            )
        )

    assert isinstance(exc_info.value, MqttBrokerUnavailableError)
    assert "offline.local" in str(exc_info.value)
    assert "secret-password" not in str(exc_info.value)
    assert "<redacted>" in str(exc_info.value)


def test_paho_source_subscribes_configured_topic_filters_only(monkeypatch) -> None:
    profile = ProtocolConnectionProfile.model_validate(
        _mqtt_profile_data(
            endpoint="mqtt://broker.local:1883",
            mqtt={
                **_load_fixture("mqtt_connection_profile.json")["mqtt"],
                "topic_filters": ["spBv1.0/OFI/DDATA/#", "ofi/site/+/telemetry"],
                "qos": 1,
                "use_tls": False,
            },
        )
    )
    created_clients: list[FakePahoClient] = []

    class CallbackAPIVersion:
        VERSION2 = object()

    class FakePahoClient:
        def __init__(self, _callback_api_version, *, client_id: str) -> None:
            self.client_id = client_id
            self.on_message = None
            self.connect_calls: list[tuple[str, int, int]] = []
            self.subscribe_calls: list[tuple[str, int]] = []
            self.loop_started = False
            self.disconnected = False
            created_clients.append(self)

        def connect(self, host: str, port: int, keepalive: int) -> None:
            self.connect_calls.append((host, port, keepalive))

        def subscribe(self, topic_filter: str, *, qos: int) -> None:
            self.subscribe_calls.append((topic_filter, qos))

        def loop_start(self) -> None:
            self.loop_started = True

        def loop_stop(self) -> None:
            self.loop_started = False

        def disconnect(self) -> None:
            self.disconnected = True

    paho_module = types.ModuleType("paho")
    mqtt_package = types.ModuleType("paho.mqtt")
    client_module = types.ModuleType("paho.mqtt.client")
    client_module.CallbackAPIVersion = CallbackAPIVersion
    client_module.Client = FakePahoClient
    paho_module.mqtt = mqtt_package
    mqtt_package.client = client_module
    monkeypatch.setitem(sys.modules, "paho", paho_module)
    monkeypatch.setitem(sys.modules, "paho.mqtt", mqtt_package)
    monkeypatch.setitem(sys.modules, "paho.mqtt.client", client_module)
    monkeypatch.setattr("factory_ingestion.mqtt_read_only_adapter.time.sleep", lambda _: None)

    messages = asyncio.run(PahoMqttMessageSource().read_configured_messages(profile))

    assert messages == []
    assert len(created_clients) == 1
    client = created_clients[0]
    assert client.client_id == "ofi-fip-packaging-readonly"
    assert client.connect_calls == [("broker.local", 1883, 30)]
    assert client.subscribe_calls == [
        ("spBv1.0/OFI/DDATA/#", 1),
        ("ofi/site/+/telemetry", 1),
    ]
    assert client.disconnected is True


def test_mqtt_adapter_has_no_publish_or_writeback_surface() -> None:
    adapter_source = (
        REPO_ROOT
        / "services"
        / "ingestion"
        / "factory_ingestion"
        / "mqtt_read_only_adapter.py"
    ).read_text(encoding="utf-8")

    assert "def publish" not in adapter_source
    assert ".publish(" not in adapter_source
    assert "writeback" not in adapter_source.lower()
