# Ingestion Service

The ingestion service validates accepted factory readings against the shared
FactoryEvent contracts and persists normalized events for downstream services.

## Current Runtime Direction

FIP uses this Docker/Demo-Factory runtime path for local integration:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Demo-Factory owns local source simulation. The ingestion service should treat
protocol readings as external source data that has already passed through a
read-only adapter boundary.

Use `docs/runtime/DOCKER_COMPOSE.md` for startup, shutdown, rebuild, logs,
health-check, and reset commands. Use `docs/runtime/TROUBLESHOOTING.md` for
Docker daemon, port conflict, Postgres, connector, API, and Workbench failures.

Use `FACTORY_STORAGE_BACKEND=postgres` and
`DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence`
inside Docker services so connector workers, the API, and Process Sentinel
share durable state. Use `FACTORY_STORAGE_BACKEND=jsonl` for focused local
tests that intentionally avoid Postgres.

## Connector Worker Runtime

The read-only connector worker entrypoint is:

```bash
python -m factory_ingestion.connector_worker
```

It loads enabled `ProtocolConnectionProfile` records from
`FACTORY_CONNECTION_PROFILES_STORE`, runs the OPC UA, MQTT, and BACnet
read-only adapters, and writes normalized FactoryEvents through
`FACTORY_STORAGE_BACKEND`. The worker loops by default and uses
`CONNECTOR_POLL_INTERVAL_SECONDS` for the delay between polls. It also accepts
`CONNECTOR_INTERVAL_SECONDS` as a backwards-compatible fallback.

For a focused one-shot local run against a JSONL store:

```bash
PYTHONPATH=packages/factory-events:services/simulator:services/ingestion:services/process-sentinel:services/api \
FACTORY_STORAGE_BACKEND=jsonl \
FACTORY_CONNECTION_PROFILES_STORE=packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
FACTORY_EVENTS_STORE=.local/storage/events.jsonl \
python -m factory_ingestion.connector_worker --once
```

The worker keeps the protocol safety boundary in the adapters: OPC UA reads
configured nodes only, MQTT consumes configured topic filters only and does not
publish command messages, and BACnet reads configured objects only without
writing commandable properties.

## Safety Boundary

Ingestion is a validation and persistence boundary. It must not perform
industrial writeback, arbitrary tag writes, product disposition, QMS/MES
writeback, or production CAPA creation. Rejected events should be routed to
dead-letter records with enough context for debugging.

## Focused Development

The repository still contains legacy local fixture commands and tests. Use them
only for focused regression work on event validation and Process Sentinel
behavior when Postgres and the full composed runtime are not needed.

Run the focused ingestion tests from the repository root:

```bash
.venv/bin/python -m pytest services/ingestion/tests
```

Run the broader backend checks with:

```bash
make test
make lint
make typecheck
```

## Contracts

FactoryEvent schemas live in `packages/factory-events`. Fixture payloads live
under `packages/test-fixtures`.

The ingestion boundary should remain stable across legacy generated fixtures,
Demo-Factory protocol fixtures, and future read-only production connectors.
