# Connector Safety Model

## Purpose

This document explains the safety boundary for protocol connection management in
the Factory Intelligence Platform. It complements
`docs/decisions/0002-production-protocol-connector-architecture.md` with the
day-to-day assumptions contributors should use when working on OPC-UA, MQTT,
BACnet, diagnostics, adapters, and the operator console.

The short version: connector management is read-only by default, local
Demo-Factory endpoints are development and test fixtures, and production
writeback is out of scope.

## Read-Only Defaults

Protocol connections may read configured sources so the platform can normalize
factory observations into `FactoryEvent` records. They must not control
equipment, mutate industrial systems, or bypass the ingestion layer.

Allowed connector behavior:

- Store and validate connection profiles for OPC-UA, MQTT, and BACnet.
- Test configured profiles with read-only diagnostics.
- Read only configured OPC-UA nodes, MQTT topic filters, or BACnet objects.
- Normalize accepted readings into the shared `FactoryEvent` model.
- Show redacted diagnostics, mapping state, source inventory, and health in the
  operator console.

Forbidden connector behavior:

- No writeback to PLCs, DCS, SCADA, OPC UA nodes, MQTT topics, BACnet objects,
  or equipment controllers.
- No arbitrary tag writes.
- No machine parameter changes.
- No product release, quarantine, hold, or other product disposition.
- No QMS/MES writeback, record closure, deviation closure, or CAPA creation.
- No production-readiness, validated-use, or GxP-readiness claim based on local
  development fixtures.

If a future issue needs any write path, it requires a separate ADR, explicit
governed-action design, policy checks, audit expectations, and human approval
before implementation.

## Connection Profile Assumptions

Connection profiles describe what the platform is allowed to read. They are not
command definitions.

Shared assumptions:

- Profiles are validated with the shared `ProtocolConnectionProfile` contract.
- Browser-facing API responses redact secret and certificate reference names.
- Raw credentials, tokens, private keys, certificate bodies, and production
  connection strings must not be returned to the browser or written to logs.
- Disabled profiles are retained for diagnostics and inventory, but they are not
  eligible for active adapter reads.
- `mapping_reference` identifies where source-to-FactoryEvent mapping should be
  resolved; adapters must not invent a production mapping silently.
- Profile CRUD and test-connection endpoints do not start protocol ingestion.

Protocol-specific assumptions:

- OPC-UA profiles use `endpoint` for the server URL and `opcua.node_ids` as the
  complete allowed read list. Diagnostics may connect, check the configured
  security settings, and read or browse only inside the configured boundary.
- MQTT profiles use `endpoint` for the broker URL and `mqtt.topic_filters` as
  the complete subscription boundary. Diagnostics and adapters may subscribe to
  configured filters and inspect sample payloads, but they must not publish
  messages or commands.
- BACnet profiles use `endpoint` for the device address and
  `bacnet.object_references` as the complete read list. Diagnostics and
  adapters may read configured device/object properties, but they must not write
  commandable properties.

## Local Demo-Factory Fixture

Local Demo-Factory endpoints exist to make connector diagnostics and UI states
testable during development. They are not a production dependency and they are
not evidence that a real plant connector is production-ready.

Use these fixture endpoints only in local development, docs, tests, or demos:

| Fixture | Endpoint or command | Purpose |
| --- | --- | --- |
| FIP API | `http://127.0.0.1:8000` | Local FastAPI API for platform state. |
| FIP Workbench | `http://127.0.0.1:3000` | Local Next.js operator console. |
| Playwright API | `http://127.0.0.1:8001` | Isolated API port used by browser tests. |
| Playwright Workbench | `http://127.0.0.1:3001` | Isolated web port used by browser tests. |
| Demo-Factory OPC-UA server | `opc.tcp://localhost:4840/ofi/demo` | External local OPC-UA fixture for read-only connector validation. |
| Local MQTT broker placeholder | `mqtt://localhost:1883` | Development broker URL documented in `.env.example`; use only with approved local fixtures. |
| BACnet fixture profile | `192.0.2.20:47808` | Documentation/test profile address from the reserved TEST-NET range, not a real device. |
| Demo-Factory checkout | `~/Documents/Open Factory Initiative/Demo-Factory` | Optional sibling repo used to compare local protocol service behavior. |

When comparing FIP diagnostics against the sibling Demo-Factory project, the
operator-console troubleshooting panel uses commands such as:

```bash
cd ~/Documents/Open\ Factory\ Initiative/Demo-Factory
docker compose ps
python -m pytest tests/test_protocol_services.py
npm run build
```

Those commands inspect the local Demo-Factory fixture only. The FIP diagnostics
pages read FIP API data. This means FIP does not inspect Demo-Factory runtime state directly.

## Data Flow

Readings from protocol adapters must follow the same path as other accepted
source events:

```text
Configured protocol source
-> read-only adapter
-> ingestion validation
-> normalized FactoryEvent
-> Process Sentinel / evidence / recommendations
-> operator console
```

Raw protocol data should not be displayed as trusted platform state until it has
passed through the ingestion and `FactoryEvent` contract boundary. Operator
console pages may show redacted profile metadata, test results, source
inventory, and mapping health, but they must stay read-only diagnostics screens.

## Contributor Checklist

Before changing connector behavior, confirm:

- The change preserves read-only defaults.
- The profile schema still rejects raw secret or certificate material.
- Browser-facing responses remain redacted.
- Diagnostics use configured sources only.
- Local Demo-Factory endpoints are described as development/test fixtures.
- Any new UI action cannot mutate mappings, write tags, control equipment,
  disposition product, or write to QMS/MES.
- Tests or docs checks cover the safety language affected by the change.
