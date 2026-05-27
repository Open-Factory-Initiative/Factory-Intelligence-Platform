# Development Status

Last reviewed: 2026-05-27

## What Currently Works

- Docker Compose starts the FIP `postgres`, `api`, `web`,
  `connector-worker`, and `sentinel-worker` services.
- The Compose stack does not start an in-repo simulator container.
  Demo-Factory runs separately as the local external protocol source fixture.
- The read-only connector worker loads Demo-Factory OPC-UA, MQTT, and BACnet
  connection fixtures and normalizes source readings into FactoryEvents.
- Docker services use Postgres-backed runtime state by default through
  `FACTORY_STORAGE_BACKEND=postgres`.
- The scheduled Process Sentinel worker reads stored FactoryEvents and writes
  advisory detections, evidence, and recommendations.
- The FastAPI API exposes runtime health, connection profile diagnostics,
  source inventory, detections, evidence, recommendations, and draft
  investigation data.
- The Next.js Workbench renders the current operator console over API state.
- `make compose-smoke` validates API health, connector-ingested events,
  readable Process Sentinel state, and Workbench rendering against the composed
  runtime.
- Focused local checks are available through `make lint`, `make typecheck`,
  `make test`, `make test-e2e`, and `cd apps/web && npm test`.

## What Is Incomplete

- Local Demo-Factory endpoints are development fixtures, not production
  connectors or validation evidence.
- Authentication, multi-tenant behavior, production deployment, Kubernetes,
  Helm, and high-availability operations are not implemented.
- Real industrial writeback, MQTT command publishing, BACnet writes, product
  disposition, and QMS/MES writeback are intentionally out of scope.
- CI hardening for the full Docker Compose smoke path can still be improved
  after the local runtime remains stable.

## How To Run The Current Runtime

Start Demo-Factory separately from a sibling checkout:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Start FIP from this repository:

```bash
cd ../Factory-Intelligence-Platform
make compose-up
make compose-ps
make compose-logs
```

Then open:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:3000
```

Stop the FIP stack with:

```bash
make compose-down
```

Use `docs/runtime/DOCKER_COMPOSE.md` for detailed startup, shutdown, rebuild,
logs, health, and smoke commands. Use `docs/runtime/TROUBLESHOOTING.md` when
Docker, Postgres, connector, API, or Workbench checks fail.

## Focused Local Development

For direct API or Workbench loops outside the full Compose stack:

```bash
make setup
make api
cd apps/web
npm run dev
```

The repository still keeps JSONL-backed fixtures for fast unit and integration
tests. Use them only for focused regression work that intentionally does not
need Postgres or the full composed runtime.

## Verified Commands

```bash
docker compose -f infra/docker/docker-compose.yml config
make compose-smoke
make lint
make typecheck
make test
make test-unit
make test-integration
make test-contract
make test-e2e
cd apps/web && npm test
```

## Recommended Next Steps

1. Keep Docker Compose runtime docs current as connector, API, and Workbench
   behavior changes.
2. Harden CI around the Dockerized runtime when the local smoke path remains
   stable enough for GitHub Actions.
3. Expand external-source coverage only through read-only connector boundaries.
4. Continue separating advisory recommendations from any future
   human-approved action routing.
