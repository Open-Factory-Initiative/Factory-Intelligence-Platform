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

The Dockerized runtime is being built across epic #232. Some FIP services may
remain placeholders until the child issues for Postgres-backed storage, service
images, connector worker, Sentinel worker, Workbench/API wording, and Compose
smoke tests land. Keep using the commands below as the shared local runtime
shape while those pieces are added.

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

If a future issue adds multiple service images and only one service needs a
rebuild, prefer rebuilding that service by name once it exists:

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
