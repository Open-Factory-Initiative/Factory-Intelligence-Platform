# Ingestion Service

The ingestion service validates accepted factory readings against the shared
FactoryEvent contracts and persists normalized events for downstream services.

## Current Runtime Direction

FIP is moving toward this Docker/Demo-Factory runtime path:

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

## Safety Boundary

Ingestion is a validation and persistence boundary. It must not perform
industrial writeback, arbitrary tag writes, product disposition, QMS/MES
writeback, or production CAPA creation. Rejected events should be routed to
dead-letter records with enough context for debugging.

## Focused Development

The repository still contains legacy local fixture commands and tests while the
Dockerized runtime is being completed. Use them only for focused regression
work on event validation and Process Sentinel behavior.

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
