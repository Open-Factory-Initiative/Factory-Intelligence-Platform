# Docker And Demo-Factory Runtime Runbook

## Purpose

This runbook replaces the old in-repo generated-data demo path as the current
runtime direction for the Factory Intelligence Platform.

For detailed Docker Compose startup, shutdown, rebuild, logs, health-check,
reset, expected URL, and troubleshooting commands, use
`docs/runtime/DOCKER_COMPOSE.md` and `docs/runtime/TROUBLESHOOTING.md`.

Demo-Factory is now the separate local source/simulation repository. FIP should
consume external Demo-Factory protocol data through read-only connectors, then
normalize readings into FactoryEvents for Process Sentinel, the API, and the
Operations Workbench.

Target flow:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

## Start Demo-Factory Separately

From a sibling checkout:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Demo-Factory owns local protocol source behavior for OPC-UA, MQTT, and BACnet
validation. Do not copy Demo-Factory services into FIP as the default runtime.

## Start FIP

From this repository:

```bash
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
docker compose -f infra/docker/docker-compose.yml down
```

Use `docker compose down` for normal shutdown. Use
`docker compose -f infra/docker/docker-compose.yml down -v` only when you
intentionally want to delete FIP named volumes such as local Postgres data.

The Compose runtime is the current local integration path for FIP. It includes
the API, Workbench, Postgres, read-only connector worker, and Process Sentinel
worker. Use `make compose-smoke` with Demo-Factory already running separately
to verify API health, connector ingestion, Process Sentinel state, and
Workbench rendering.

## Focused Local Development

For focused API or Workbench development outside the full Compose stack:

```bash
make setup
make api
cd apps/web
npm run dev
```

Use this direct process only as a local development loop. It is not the target
microservices runtime.

## Safety Boundary

FIP connector work is read-only by default. The runtime must not perform
industrial writeback, arbitrary tag writes, product disposition, or QMS/MES
writeback. Local Docker and Demo-Factory validation does not prove production
readiness, validated GxP use, electronic signatures, or compliance status.

See `docs/CONNECTOR_SAFETY_MODEL.md` for the connector safety model.

## Related Work

- #232 - Dockerized Factory Intelligence Platform microservices runtime.
- #234 - Add detailed Docker Compose runtime documentation.
- #235 - Add Postgres-backed runtime storage.
- #236 - Add Docker images for API, web, connector worker, and Sentinel worker.
- #237 - Add Demo-Factory protocol connection fixtures.
- #238 - Add connector worker runtime.
- #239 - Add scheduled Process Sentinel worker.
- #240 - Update API and Workbench runtime wording.
- #241 - Add Compose smoke test.
