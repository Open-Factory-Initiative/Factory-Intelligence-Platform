# Development Guide

## Prerequisites

Recommended local tools:

- Git
- Docker Desktop or compatible Docker runtime
- Node.js LTS
- Python 3.12+
- Make
- Codex CLI
- A code editor

## Clone

```bash
git clone https://github.com/Open-Factory-Initiative/Factory-Intelligence-Platform.git
cd Factory-Intelligence-Platform
```

## Install Codex CLI

```bash
npm i -g @openai/codex
```

Then run:

```bash
codex
```

## First Codex Session

From the repo root:

```text
Read AGENTS.md, PLANS.md, CODE_REVIEW.md, docs/START_HERE_FOR_CODEX.md, docs/ARCHITECTURE.md, docs/MVP_SCOPE.md, and docs/TESTING.md.

Do not write code yet. Inspect the repository and propose a first implementation plan.
```

## Recommended Branch Workflow

```bash
git checkout -b docs/codex-starter-kit
```

For implementation:

```bash
git checkout -b feat/read-only-runtime-slice
```

## Local Development Target

The current direction is a Docker Compose runtime that consumes external
Demo-Factory protocol data through read-only connectors.

Use `docs/runtime/DOCKER_COMPOSE.md` as the detailed runtime guide and
`docs/runtime/TROUBLESHOOTING.md` for Docker daemon, port conflict, Postgres,
connector, API, and Workbench failures.

Start Demo-Factory separately from a sibling checkout:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Start FIP from this repository:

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

For focused API or Workbench development outside the full composed stack, run:

```bash
make setup
make api
cd apps/web
npm run dev
```

Use `make api-reload` when you want the FastAPI process to restart after file
changes. The default `make api` command avoids file watching so it is more
reliable in constrained agent and CI environments.

To start the local PostgreSQL service for durable storage work:

```bash
make dev-db
```

The local Operations Workbench runs from `apps/web` and defaults to the local
API:

```bash
make api
cd apps/web
npm run dev
```

Open `http://127.0.0.1:3000` for the Workbench and
`http://127.0.0.1:8000/docs` for the FastAPI docs.

Current skeleton components:

- `packages/factory-events` — shared event contracts
- `services/simulator` — legacy local fixture code, not the default runtime path
- `services/ingestion` — read-only connector worker, validation, and
  dead-letter handling
- `services/process-sentinel` — drift rules, evidence, recommendations
- `services/api` — FastAPI endpoints for the MVP state
- `infra/docker` — Docker Compose runtime for Postgres, API, Workbench,
  connector worker, and Sentinel worker

## Connector Fixture Safety

Connector management for OPC-UA, MQTT, and BACnet is read-only by default.
Local Demo-Factory endpoints are development/test fixtures, not production
dependencies. Use `docs/CONNECTOR_SAFETY_MODEL.md` when working on connection
profiles, protocol diagnostics, read-only adapters, or the Tag/Source Browser.

Useful local fixture endpoints:

- FIP API: `http://127.0.0.1:8000`
- FIP Workbench: `http://127.0.0.1:3000`
- Playwright API: `http://127.0.0.1:8001`
- Playwright Workbench: `http://127.0.0.1:3001`
- Demo OPC-UA server: `opc.tcp://localhost:4840/ofi/demo`
- Local MQTT broker placeholder: `mqtt://localhost:1883`

Do not use local fixtures as production-readiness evidence. They must not be
used to justify writeback, arbitrary tag writes, product disposition, or QMS/MES
writeback.

## Environment Variables

Create `.env.example` before requiring `.env`.

Recommended pattern:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/factory_intelligence
FACTORY_STORAGE_BACKEND=jsonl
MQTT_BROKER_URL=mqtt://localhost:1883
APP_ENV=development
LOG_LEVEL=info
FACTORY_EVENTS_STORE=.local/storage/events.jsonl
SENTINEL_STATE_DIR=.local/storage/sentinel
```

Use `FACTORY_STORAGE_BACKEND=postgres` with
`DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence`
inside Docker Compose services. Keep `FACTORY_STORAGE_BACKEND=jsonl` for
lightweight local tests and direct development loops that do not need Postgres.

Do not commit real secrets.

## Commit Guidance

Good commit examples:

```text
docs: add codex starter architecture
feat(simulator): add seeded drift scenario generator
test(sentinel): cover gradual drift rule
```

## Pull Request Guidance

Every PR should include:

- Summary
- Why the change was made
- Test evidence
- Documentation updates
- Screenshots for UI changes
- Risks or follow-up work
