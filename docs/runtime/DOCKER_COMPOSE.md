# Docker Compose Runtime

## Purpose

This document is the current local runtime guide for running the Factory
Intelligence Platform alongside the separate Demo-Factory source stack.

Target runtime flow:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

The Dockerized runtime from epic #232 is the current local integration path.
The FIP Compose stack defines the API, Workbench, connector worker, Process
Sentinel worker, and Postgres service shape. `make compose-smoke` provides the
local end-to-end smoke path for this composed runtime.

## Dependency Order

Start Demo-Factory first. It is the local development source fixture for
industrial-style protocol data. Demo-Factory validation is not production
validation evidence and must not be used to claim validated GxP use,
electronic signatures, compliance status, or production readiness.

Then start FIP. FIP should consume Demo-Factory protocol data through read-only
connectors, normalize readings into FactoryEvents, and expose API and
Workbench views over platform state.

Docker services should use Postgres-backed runtime state by default:

```env
FACTORY_STORAGE_BACKEND=postgres
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence
```

Use `FACTORY_STORAGE_BACKEND=jsonl` only for focused local tests or direct
development loops that intentionally avoid Postgres.

The default Compose services use explicit runtime variables:

| Variable | Default | Used by |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql://postgres:postgres@postgres:5432/factory_intelligence` | API, connector worker, Sentinel worker |
| `FACTORY_CONNECTION_PROFILES_STORE` | `.local/storage/connection_profiles.json` | API and connector profile loading |
| `FIP_API_PORT` | `8000` | Host port for the FIP API |
| `FIP_WEB_PORT` | `3000` | Host port for the FIP Workbench |
| `FIP_PUBLIC_API_URL` | `http://localhost:8000` | Workbench browser bundle API target |
| `FIP_API_URL` | `http://api:8000` | Container-to-container API target |
| `DEMO_FACTORY_HOST` | `host.docker.internal` | Connector worker source host note |
| `DEMO_FACTORY_OPCUA_ENDPOINT` | `opc.tcp://host.docker.internal:4840/freeopcua/server/` | Demo-Factory OPC-UA source endpoint |
| `DEMO_FACTORY_MQTT_ENDPOINT` | `mqtt://host.docker.internal:1883` | Demo-Factory MQTT source endpoint |
| `DEMO_FACTORY_BACNET_ENDPOINT` | `host.docker.internal:47808` | Demo-Factory BACnet source endpoint |
| `CONNECTOR_POLL_INTERVAL_SECONDS` | `30` | Connector worker poll interval |
| `CONNECTOR_INTERVAL_SECONDS` | `30` | Backwards-compatible connector interval fallback |
| `SENTINEL_RUN_INTERVAL_SECONDS` | `60` | Process Sentinel worker run interval |
| `SENTINEL_INTERVAL_SECONDS` | `60` | Backwards-compatible Sentinel interval fallback |

## Start Demo-Factory

From a sibling checkout:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Useful Demo-Factory checks:

```bash
docker compose ps
docker compose logs -f
```

## Start FIP

From this repository:

```bash
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
```

Use `--build` when Dockerfiles, dependency files, or Compose service
configuration changed. If you only need to restart existing containers without
rebuilding images, use:

```bash
docker compose -f infra/docker/docker-compose.yml up
```

The FIP stack includes these default services:

- `postgres`
- `api`
- `web`
- `connector-worker`
- `sentinel-worker`

It does not start an in-repo simulator service. Start Demo-Factory separately
when connector source data is required.

The Workbench intentionally separates browser-visible and server-side API
targets. Browser requests and displayed integration details use
`FIP_PUBLIC_API_URL` through `NEXT_PUBLIC_API_BASE_URL`, while server-rendered
Next.js requests inside the `web` container use `FIP_API_URL`. In Compose, that
server-side URL should remain `http://api:8000`; `http://localhost:8000` points
back at the `web` container from inside Docker and can cause the overview to
show an API connection issue even when the host can reach API health.

The `connector-worker` service runs:

```bash
python -m factory_ingestion.connector_worker
```

That worker loads enabled connection profiles from
`FACTORY_CONNECTION_PROFILES_STORE`, calls the read-only OPC UA, MQTT, and
BACnet adapters, and writes normalized FactoryEvents through the configured
event store backend. Source unavailability is logged and retried on the next
poll instead of crashing the whole Compose stack unnecessarily.

The `sentinel-worker` service runs:

```bash
python -m process_sentinel.worker
```

That worker reads FactoryEvents from the configured event store, runs the
current Process Sentinel advisory rules, and writes detections, evidence, and
recommendations through the configured Sentinel state store. Each run logs the
event, detection, evidence, and recommendation counts. Transient storage errors
are logged and retried on the next interval.

Equivalent Makefile wrappers are available:

```bash
make compose-up
make compose-ps
make compose-logs
make compose-config
make compose-down
```

## Compose Smoke Test

Before opening a PR that touches the Docker runtime, run the Compose smoke test
with Demo-Factory already running separately:

```bash
cd ../Demo-Factory
docker compose up -d --build

cd ../Factory-Intelligence-Platform
make compose-smoke
```

The smoke target uses host ports `18000` for the FIP API and `13000` for the
FIP Workbench so it can run while the full Demo-Factory stack owns ports `8000`
and `3000`. Override `COMPOSE_SMOKE_API_PORT` and `COMPOSE_SMOKE_WEB_PORT` if
those ports are busy.

The smoke command starts or verifies the FIP Compose stack with the checked-in
Demo-Factory connection profile fixtures, short connector/Sentinel polling
intervals, and Postgres-backed runtime state. It verifies:

- `docker compose -f infra/docker/docker-compose.yml ps` includes `postgres`,
  `api`, `web`, `connector-worker`, and `sentinel-worker`.
- `GET http://localhost:18000/health` returns healthy runtime metadata,
  including `source_mode`, `storage_backend`, and `connector_mode`.
- Connector ingestion has produced FactoryEvents through the composed API, and
  `connector-worker` logs show emitted events during the smoke run.
- Process Sentinel detection state is readable. No detections is an acceptable
  state when the external-source data has not crossed an advisory rule; inspect
  `sentinel-worker` logs if detections were expected.
- The Workbench renders at `http://localhost:3000`.

If no FactoryEvents are available, or if the event store appears to contain
stale data without current connector emissions, the smoke command exits
non-zero with missing-source guidance and prints useful `docker compose ps`,
API, connector-worker, sentinel-worker, and web log output. Start with these
recovery commands:

```bash
cd ../Demo-Factory
docker compose ps

cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs --tail=100 connector-worker
curl http://localhost:18000/health
```

## Load Demo-Factory Connection Fixtures

Checked-in read-only Demo-Factory connection profile fixtures live in:

```text
packages/test-fixtures/demo-factory-connection-profiles/
```

For direct local API development, copy the combined fixture store into the
default local profile path:

```bash
mkdir -p .local/storage
cp packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  .local/storage/connection_profiles.json
```

For Docker Compose, point the API and connector services at the fixture store
inside the image:

```bash
FACTORY_CONNECTION_PROFILES_STORE=/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  docker compose -f infra/docker/docker-compose.yml up --build
```

Or use the same variable with the Makefile wrapper:

```bash
FACTORY_CONNECTION_PROFILES_STORE=/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  make compose-up
```

The fixtures use `host.docker.internal` so FIP containers can reach the
separate Demo-Factory stack running on the host. Override `DEMO_FACTORY_HOST`
and the protocol endpoint variables if your Docker runtime needs a different
host address.

## Inspect FIP

List containers and their health:

```bash
docker compose -f infra/docker/docker-compose.yml ps
```

Follow logs for all FIP services:

```bash
docker compose -f infra/docker/docker-compose.yml logs -f
```

Follow one service when troubleshooting:

```bash
docker compose -f infra/docker/docker-compose.yml logs -f postgres
```

Check API health when the API container is available:

```bash
curl http://localhost:8000/health
```

Validate the Compose file without starting containers:

```bash
docker compose -f infra/docker/docker-compose.yml config
```

## Expected Local URLs

| Surface | URL | Notes |
| --- | --- | --- |
| API health | `http://localhost:8000/health` | FastAPI health endpoint once the API service is in Compose. |
| OpenAPI docs | `http://localhost:8000/docs` | FastAPI interactive API docs. |
| Workbench | `http://localhost:3000` | Next.js Operations Workbench once the web service is in Compose. |
| Workbench protocol diagnostics | `http://localhost:3000/protocol-diagnostics` | UI for read-only connection and mapping diagnostics. |
| Connection profiles API | `http://localhost:8000/connection-profiles` | Read/list configured connection profiles. |
| Connection test API | `POST http://localhost:8000/connection-profiles/{profile_id}/test` | Read-only diagnostic endpoint; must not write to protocol sources. |

## Stop FIP

Stop and remove FIP containers and networks while keeping named volumes:

```bash
docker compose -f infra/docker/docker-compose.yml down
```

Use this for normal shutdown. It keeps local Postgres data and other named
volumes so the next startup can reuse state.

## Reset FIP Volumes

Reset FIP volumes only when intended:

```bash
docker compose -f infra/docker/docker-compose.yml down -v
```

Use `down -v` only when you intentionally want to delete named volumes, such as
resetting local Postgres data or clearing a broken local runtime state. Do not
use it when you need to preserve ingested events, connection profiles, or other
state for debugging.

## Rebuild After Dependency Changes

When service dependencies or Dockerfiles change, rebuild FIP:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

If only one service needs a rebuild, prefer rebuilding that service by name:

```bash
docker compose -f infra/docker/docker-compose.yml up --build api
```

## Safety Boundary

The local runtime remains read-only toward external industrial-style sources.
FIP must not perform industrial writeback, arbitrary tag writes, MQTT command
publishing, BACnet writes, product disposition, QMS/MES integration, or
production CAPA creation.

Demo-Factory is a local development source fixture. It is useful for protocol
integration and smoke testing, but it is not production validation evidence.

## Troubleshooting

Use `docs/runtime/TROUBLESHOOTING.md` for Docker daemon, port conflict,
Postgres, connector, API, and Workbench failures.
