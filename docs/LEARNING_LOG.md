# Learning Log

This file should be updated by Codex after each meaningful change.

## Template

```markdown
## YYYY-MM-DD - <task name>

### What changed

### Why it matters

### How it works

### How to run it

### How to test it

### Key files

### What to learn next
```

## 2026-05-27 - Docker Workbench API routing fix

### What changed

Updated the Workbench API URL resolution so server-rendered requests use the
Compose-internal API service URL while browser-facing UI keeps the public host
API URL.

### Why it matters

The Dockerized Workbench runs Next.js inside the `web` container. From that
container, `localhost:8000` points back at the web container, not the FastAPI
service. Using `FIP_API_URL=http://api:8000` for server-side requests prevents
false API connection errors when the host API health check is already passing.

### How it works

`NEXT_PUBLIC_API_BASE_URL` remains the public browser target and integration
display value. Server-side fetches call a runtime resolver that prefers
`FIP_API_URL` when no browser `window` is present, then falls back to the public
API URL for direct local development.

### How to run it

```bash
docker compose -f infra/docker/docker-compose.yml up -d --build web
curl http://localhost:8000/health
curl http://localhost:3000
```

### How to test it

```bash
cd apps/web && npm test
cd apps/web && npm run typecheck
cd apps/web && npm run build
.venv/bin/python -m pytest services/simulator/tests/test_docker_compose_runtime_docs.py
```

### Key files

- `apps/web/lib/api-config.ts`
- `apps/web/lib/api-client.ts`
- `apps/web/README.md`
- `docs/runtime/DOCKER_COMPOSE.md`
- `services/simulator/tests/test_docker_compose_runtime_docs.py`

### What to learn next

Review other browser/server shared configuration values for the same
container-networking split before moving the Compose smoke path into CI.

## 2026-05-27 - Overview context questions

### What changed

Added a global overview context question flow and moved Process Sentinel into
its own workflow entry route at `/process-sentinel`.

### Why it matters

The Workbench landing page now reads as factory-level runtime context instead
of the first step in the Process Sentinel workflow. Operators can ask supported
questions about current context, detections, evidence, recommendations, and
source health without introducing model calls or writeback behavior.

### How it works

The API exposes `POST /context/questions`. The endpoint uses deterministic
keyword intent matching over existing browser-safe data: domain context,
Sentinel detections, evidence, recommendations, runtime health, and connection
profile summaries. Unsupported questions return `confidence: "unsupported"`
with example questions instead of guessing.

### How to run it

```bash
make api
cd apps/web
npm run dev
```

Open `/` for the global overview or `/process-sentinel` for the Sentinel
workflow entry point.

### How to test it

```bash
.venv/bin/python -m pytest services/api/tests/test_api.py
cd apps/web && npm test
cd apps/web && npm run test:e2e
```

### Key files

- `services/api/factory_api/context_questions.py`
- `services/api/factory_api/main.py`
- `apps/web/app/context-question-panel.tsx`
- `apps/web/app/page.tsx`
- `apps/web/app/process-sentinel/page.tsx`
- `apps/web/lib/api-client.ts`
- `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md`

### What to learn next

Plan any AI-backed context assistant separately around the documented local
model gateway and Factory Memory direction, after deterministic browser-safe
answers remain reliable.

## 2026-05-27 - Dockerized runtime epic status cleanup

### What changed

Updated current runtime status and runbook wording so the documentation treats
the Docker Compose path from epic #232 as the active local integration runtime,
not a future placeholder. Added regression coverage for stale wording that
would reintroduce the old placeholder or simulator-default framing.

### Why it matters

The child issues already supplied the composed API, Workbench, Postgres,
connector worker, Sentinel worker, external Demo-Factory source fixtures, and
Compose smoke path. Closing the epic safely requires the entry-point docs to
match that implemented behavior.

### How it works

The docs now describe Demo-Factory running separately, FIP Compose running the
platform services, connector ingestion normalizing source readings into
FactoryEvents, Postgres-backed runtime state in Docker, and Process Sentinel
reading that stored state. The doc regression test checks those claims and
blocks stale placeholder language from returning to current runtime docs.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build

cd ../Factory-Intelligence-Platform
make compose-up
make compose-smoke
make compose-down
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_runtime_docs_transition.py services/simulator/tests/test_docker_compose_runtime_docs.py
make lint
make typecheck
make test
cd apps/web && npm test
```

### Key files

- `DEVELOPMENT_STATUS.md`
- `README.md`
- `docs/runtime/DOCKER_COMPOSE.md`
- `docs/DEMO_RUNBOOK.md`
- `docs/DEVELOPMENT.md`
- `apps/web/README.md`
- `services/ingestion/README.md`
- `services/simulator/tests/test_runtime_docs_transition.py`

### What to learn next

Keep the Docker Compose smoke path reliable enough to promote into CI without
turning local Demo-Factory fixtures into production-readiness evidence.

## 2026-05-27 - Scheduled Process Sentinel worker

### What changed

Added a scheduled Process Sentinel worker entrypoint and wired the FIP Compose
`sentinel-worker` service to run it directly.

### Why it matters

The Docker runtime can now run Process Sentinel repeatedly against stored
external-source FactoryEvents without relying on manual `make demo-*` commands.
The worker still produces advisory detections and recommendations only.

### How it works

`process_sentinel.worker` builds the configured event store and Sentinel state
store, then loops over the existing deterministic `run_sentinel` rules. Each
run logs the input event count plus detection, evidence, and recommendation
counts. Empty event stores produce an empty saved state, and transient storage
errors are logged and retried on the next interval.

### How to run it

```bash
PYTHONPATH=packages/factory-events:services/simulator:services/ingestion:services/process-sentinel:services/api \
FACTORY_STORAGE_BACKEND=jsonl \
FACTORY_EVENTS_STORE=.local/storage/events.jsonl \
SENTINEL_STATE_DIR=.local/storage/sentinel \
python -m process_sentinel.worker --once
```

For Compose, use:

```bash
SENTINEL_RUN_INTERVAL_SECONDS=60 make compose-up
```

### How to test it

```bash
.venv/bin/python -m pytest services/process-sentinel/tests/test_worker.py
make test-unit
make test-integration
make lint
make typecheck
```

### Key files

- `services/process-sentinel/process_sentinel/worker.py`
- `services/process-sentinel/tests/test_worker.py`
- `infra/docker/docker-compose.yml`
- `services/process-sentinel/README.md`
- `docs/runtime/DOCKER_COMPOSE.md`

### What to learn next

Add the Compose smoke test that verifies connector ingestion, Sentinel output,
API health, and Workbench rendering in one end-to-end path.

## 2026-05-27 - Connector worker runtime

### What changed

Added the long-running read-only connector worker entrypoint and wired the FIP
Compose `connector-worker` service to run it directly.

### Why it matters

The Docker runtime now has a single ingestion worker that loads enabled
Demo-Factory connection profiles, runs the existing protocol adapters, and
writes normalized FactoryEvents through the configured event store backend.

### How it works

`factory_ingestion.connector_worker` builds one event store from
`FACTORY_STORAGE_BACKEND`, then loops over the OPC UA, MQTT, and BACnet
read-only adapters. Each adapter remains responsible for the protocol safety
boundary: configured OPC UA nodes only, configured MQTT topic filters only, and
configured BACnet objects only. Source failures are logged and retried on the
next poll.

### How to run it

```bash
PYTHONPATH=packages/factory-events:services/simulator:services/ingestion:services/process-sentinel:services/api \
FACTORY_CONNECTION_PROFILES_STORE=packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
FACTORY_STORAGE_BACKEND=jsonl \
FACTORY_EVENTS_STORE=.local/storage/events.jsonl \
python -m factory_ingestion.connector_worker --once
```

For Compose, use:

```bash
FACTORY_CONNECTION_PROFILES_STORE=/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
make compose-up
```

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_connector_worker.py
make test-integration
make lint
make typecheck
```

### Key files

- `services/ingestion/factory_ingestion/connector_worker.py`
- `services/ingestion/tests/test_connector_worker.py`
- `infra/docker/docker-compose.yml`
- `docs/runtime/DOCKER_COMPOSE.md`
- `services/ingestion/README.md`

### What to learn next

Expand the real protocol readers behind the same read-only adapter contracts
once the runtime smoke path is stable.

## 2026-05-27 - Demo-Factory connection profile fixtures

### What changed

Added checked-in Demo-Factory connection profile fixtures for OPC-UA, MQTT, and
BACnet, plus a combined `connection_profiles.json` store that can be loaded by
the FIP API or mounted into the Compose runtime.

### Why it matters

FIP needs safe local protocol source fixtures before the connector worker can
ingest Demo-Factory data. These profiles describe only read-only diagnostics
and ingestion boundaries, with no secrets, real plant names, customer data, or
production credentials.

### How it works

The fixtures validate against the shared `ProtocolConnectionProfile` contract.
OPC-UA points at the verified Demo-Factory `/freeopcua/server/` endpoint and
configured Demo-Factory node paths. MQTT uses only CR-01 Sparkplug-style
DBIRTH/DDATA topic filters. BACnet is disabled by default and lists only the
configured CR-01 object references. Each profile uses an explicit unmapped
`mapping_reference` until source-to-FactoryEvent mapping is expanded.

### How to run it

For direct local API development:

```bash
mkdir -p .local/storage
cp packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  .local/storage/connection_profiles.json
make api
```

For Compose:

```bash
FACTORY_CONNECTION_PROFILES_STORE=/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  make compose-up
```

### How to test it

```bash
make test-contract
make test-integration
.venv/bin/python -m pytest packages/factory-events/tests/test_demo_factory_connection_profile_fixtures.py
```

### Key files

- `packages/test-fixtures/demo-factory-connection-profiles/`
- `packages/factory-events/tests/test_demo_factory_connection_profile_fixtures.py`
- `docs/runtime/DOCKER_COMPOSE.md`
- `docs/CONNECTOR_SAFETY_MODEL.md`

### What to learn next

Implement the connector worker runtime that reads these profiles, applies
source-to-event mappings, and writes normalized FactoryEvents without adding
industrial writeback.

## 2026-05-27 - Compose service images

### What changed

Added Docker build definitions for the shared Python runtime and the Next.js
Workbench, then expanded the FIP Compose stack to include `postgres`, `api`,
`web`, `connector-worker`, and `sentinel-worker`. The default FIP Compose file
no longer starts the in-repo `opcua-simulator`.

### Why it matters

Issue #236 establishes the container shape for the Dockerized runtime without
turning this issue into connector or Sentinel feature work. Demo-Factory stays
separate, and the FIP services use explicit configuration for Postgres, API
URLs, Demo-Factory source endpoints, and worker intervals.

### How it works

`infra/docker/python-runtime.Dockerfile` builds one Python image that can run
the FastAPI app, the existing OPC-UA demo ingestion entrypoint, or the Process
Sentinel CLI. Compose supplies different commands for each service. The web
image builds the Next.js Workbench and exposes it on port `3000`. Postgres
remains the shared runtime store, initialized from
`services/ingestion/schema.sql`.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build

cd ../Factory-Intelligence-Platform
make compose-up
curl http://localhost:8000/health
make compose-down
```

### How to test it

```bash
make compose-config
make lint
make typecheck
make test
cd apps/web && npm test
```

### Key files

- `.dockerignore`
- `infra/docker/python-runtime.Dockerfile`
- `apps/web/Dockerfile`
- `infra/docker/docker-compose.yml`
- `Makefile`
- `docs/runtime/DOCKER_COMPOSE.md`

### What to learn next

Replace the temporary scheduled connector command with the full read-only
connector worker runtime from the next issue, then add the Compose smoke path
that proves API health, ingestion, Sentinel output, and Workbench rendering
together.

## 2026-05-26 - Postgres-backed runtime storage

### What changed

Added configuration-based runtime storage selection for JSONL or Postgres,
completed Postgres event reads, added Postgres-backed Process Sentinel state
storage, and expanded the Postgres schema for evidence, recommendation,
approval, and audit state.

### Why it matters

The Dockerized runtime needs the API, connector workers, and Process Sentinel
workers to share durable state. JSONL remains useful for lightweight tests, but
Docker services now have a clear `FACTORY_STORAGE_BACKEND=postgres` path.

### How it works

`FACTORY_STORAGE_BACKEND=jsonl` keeps the existing file-backed behavior.
`FACTORY_STORAGE_BACKEND=postgres` uses `DATABASE_URL` to create
`PostgresEventStore` and `PostgresSentinelStateStore` instances. Events are
stored in `factory_events`, while detections, evidence, recommendations,
approval decisions, and audit events are stored in the runtime tables defined
by `services/ingestion/schema.sql`.

### How to run it

For Docker services:

```env
FACTORY_STORAGE_BACKEND=postgres
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence
```

For direct local tests without Postgres:

```env
FACTORY_STORAGE_BACKEND=jsonl
```

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_postgres_event_store.py services/process-sentinel/tests/test_postgres_state_store.py services/api/tests/test_postgres_runtime_api.py
FACTORY_TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/factory_intelligence .venv/bin/python -m pytest services/ingestion/tests/test_postgres_event_store.py services/process-sentinel/tests/test_postgres_state_store.py services/api/tests/test_postgres_runtime_api.py
make test
make test-integration
docker compose -f infra/docker/docker-compose.yml config
```

### Key files

- `services/ingestion/factory_ingestion/storage.py`
- `services/process-sentinel/process_sentinel/storage.py`
- `services/api/factory_api/main.py`
- `services/ingestion/schema.sql`
- `infra/docker/docker-compose.yml`

### What to learn next

Wire the Docker API, connector worker, and Sentinel worker services to these
Postgres-backed stores so Compose can exercise the shared runtime state
end-to-end.

## 2026-05-26 - Docker Compose runtime documentation

### What changed

Added `docs/runtime/DOCKER_COMPOSE.md` and
`docs/runtime/TROUBLESHOOTING.md` as the detailed local runtime references for
running FIP alongside the separate Demo-Factory source stack.

### Why it matters

Contributors now have one place for startup, shutdown, rebuild, logs,
health-check, reset, expected URL, and troubleshooting commands while the
Dockerized runtime epic lands service by service.

### How it works

The runtime docs keep the dependency order explicit: start Demo-Factory first,
then start FIP. Demo-Factory provides local development source fixtures, while
FIP consumes those sources through read-only connectors, normalizes readings
into FactoryEvents, and exposes API and Workbench views over platform state.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build

cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
docker compose -f infra/docker/docker-compose.yml down
```

Use `docker compose -f infra/docker/docker-compose.yml down -v` only when
intentionally deleting FIP named volumes such as local Postgres data.

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_docker_compose_runtime_docs.py
docker compose -f infra/docker/docker-compose.yml config
make test
make lint
make typecheck
cd apps/web && npm test
```

### Key files

- `docs/runtime/DOCKER_COMPOSE.md`
- `docs/runtime/TROUBLESHOOTING.md`
- `services/simulator/tests/test_docker_compose_runtime_docs.py`

### What to learn next

Use these runtime docs as the command baseline while adding Postgres-backed
storage, service images, connector workers, scheduled Sentinel execution, and
Compose smoke tests in the remaining Dockerized runtime issues.

## 2026-05-26 - Runtime documentation direction cleanup

### What changed

Rewrote the current runtime docs and prompts so FIP no longer presents the
in-repo simulator as the default development or demo path. The current direction
is Docker Compose plus external Demo-Factory protocol data consumed through
read-only connectors.

### Why it matters

Demo-Factory now owns local source simulation. FIP docs should teach
contributors to treat protocol data as an external source, normalize readings
into FactoryEvents, and keep industrial writeback out of the MVP runtime.

### How it works

The docs now describe this flow:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Historical entries were preserved so earlier simulator-backed learning context
remains available, but new contributor-facing docs point to the Docker and
external-source runtime direction.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build

cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_runtime_docs_transition.py
make test
cd apps/web && npm test
make docs
```

### Key files

- `README.md`
- `docs/DEMO_RUNBOOK.md`
- `docs/demo/`
- `prompts/03-synthetic-factory-simulator.md`
- `services/simulator/tests/test_runtime_docs_transition.py`

### What to learn next

Use the rewritten runtime docs as the baseline while implementing the remaining
Dockerized runtime issues for Postgres storage, connector workers, Sentinel
scheduling, and Compose smoke tests.

## 2026-05-26 - Connector management epic readiness

### What changed

Added an epic-level regression test for the protocol connection management and
operator console workstream.

### Why it matters

Issue #206 was implemented through a series of smaller schema, API, adapter,
Workbench, diagnostics, tag/source browser, test, and safety-doc issues. The
new regression test gives the parent epic one compact guard that checks those
surfaces still exist together.

### How it works

The test validates the OPC-UA, MQTT, and BACnet profile fixtures with the shared
contract, checks browser redaction of secret and certificate references, verifies
read-only structured test-connection errors, confirms the operator console
contains Sentinel and protocol-operation surfaces, checks read-only adapters
emit normalized `FactoryEvent` measurements, and asserts the safety docs reject
writeback and production-readiness claims.

### How to run it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_connection_management_epic_readiness.py
```

### How to test it

```bash
make test
make lint
make typecheck
cd apps/web && npm test
cd apps/web && npm run lint
cd apps/web && npm run typecheck
make docs
git diff --check
```

### Key files

- `services/simulator/tests/test_connection_management_epic_readiness.py`
- `docs/LEARNING_LOG.md`

### What to learn next

Use this test as a parent-epic smoke guard when future connector work changes
profile contracts, protocol diagnostics, adapter source emission, or operator
console navigation.

## 2026-05-26 - Connector safety documentation

### What changed

Added a focused connector safety model document and linked it from the
architecture, security, and development guides. The new doc explains read-only
connector defaults, OPC-UA/MQTT/BACnet connection profile assumptions, local
Demo-Factory fixture endpoints, and explicit forbidden writeback behavior.

### Why it matters

The connector-management work now has one practical reference for contributors
building diagnostics, adapters, and operator-console views without accidentally
implying industrial control, product disposition, QMS/MES writeback, or
production readiness.

### How it works

The doc keeps connector reads on the normal data path: configured protocol
source, read-only adapter, ingestion validation, normalized `FactoryEvent`,
Process Sentinel/evidence/recommendations, and the operator console. Local
Demo-Factory endpoints are documented as development/test fixtures only.

### How to run it

Open `docs/CONNECTOR_SAFETY_MODEL.md` when working on connection profiles,
protocol diagnostics, read-only adapters, or the Tag/Source Browser.

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_connector_safety_model_docs.py
make docs
git diff --check
```

### Key files

- `docs/CONNECTOR_SAFETY_MODEL.md`
- `docs/ARCHITECTURE.md`
- `docs/SECURITY_MODEL.md`
- `docs/DEVELOPMENT.md`
- `services/simulator/tests/test_connector_safety_model_docs.py`

### What to learn next

Review the connector diagnostics UI against this safety model before adding any
new protocol actions. Any future write path should start with a separate ADR and
governed-action design, not a small extension to the current read-only profiles.

## 2026-05-26 - CI checkout permissions

### What changed

Added explicit read permissions for repository contents in the GitHub Actions CI
workflow.

### Why it matters

PR #231 CI failed before any lint, typecheck, or test command could run because
each job hit a `403` while `actions/checkout` tried to fetch the repository.
When organization or repository defaults restrict the GitHub Actions token, the
workflow needs to ask for the read permission it depends on.

### How it works

The workflow-level `permissions` block grants `contents: read` to all jobs. That
lets checkout read the commit under test while keeping the token scoped to the
minimum permission needed by the current CI jobs.

### How to run it

Open a pull request or push to `main`; the existing CI workflow will start
automatically.

### How to test it

```bash
git diff --check
```

Then re-run the failed GitHub Actions jobs for PR #231 and confirm they pass
checkout and continue into the existing lint, typecheck, and test steps.

### Key files

- `.github/workflows/ci.yml`

### What to learn next

Review the workflow warning about Node.js 20-based actions and plan an
`actions/checkout` upgrade separately from this checkout-permission fix.

## 2026-05-26 - Tag/Source Browser progressive disclosure

### What changed

Redesigned the Tag/Source Browser so the same source inventory appears through
compact filters, filtered summary counts, grouping controls, collapsible result
groups, and a read-only Source Details drawer.

### Why it matters

Duplicate source references can appear across multiple connection profiles. The
default Source grouping collapses those repeated-looking entries so operators
can understand one tag first, then expand only when they need per-profile
details.

### How it works

The page still loads connection profiles, process signals, equipment, areas, and
events through the existing API calls. Client-side helpers derive source entries,
compute rollups from the filtered results, group by Source, Connection, Asset,
or FactoryEvent, and move row-level fields into the drawer.

### How to run it

```bash
make api
cd apps/web
npm run dev
```

Then open `/tag-source-browser`.

### How to test it

```bash
cd apps/web && npm test
cd apps/web && npm run lint
cd apps/web && npm run typecheck
cd apps/web && npm run build
```

Rendered QA used the already-running local Workbench at
`http://127.0.0.1:3000/tag-source-browser` with the local API at
`http://127.0.0.1:8000`.

### Key files

- `apps/web/app/tag-source-browser/tag-source-browser-workspace.tsx`
- `apps/web/app/globals.css`
- `apps/web/e2e/operations-workbench-demo.spec.ts`
- `apps/web/tests/app-shell.test.mjs`

### What to learn next

Replace derived mapping state with explicit mapping records when the mapping API
lands, then move grouping tests from source inspection into data-driven unit
coverage.

## 2026-05-26 - Tag/Source Browser responsive sizing

### What changed

Fixed a page-level horizontal scrollbar in the Tag/Source Browser when the
Workbench was resized into a narrower side-by-side window.

### Why it matters

The results tables can still scroll inside their own table wrappers when columns
need more room, but the whole page should not become wider than the viewport.
Keeping overflow local makes the diagnostics screen easier to use on split
screens and smaller laptops.

### How it works

The compact filter toolbar now switches to its two-column responsive layout at a
larger viewport breakpoint. That accounts for the persistent operator sidebar,
which reduces the actual content width before the page itself reaches tablet
breakpoints.

### How to run it

```bash
make api
cd apps/web
npm run dev
```

Then open `/tag-source-browser` and resize the browser around common split-screen
widths such as 1280px, 880px, and 760px.

### How to test it

```bash
cd apps/web && npm test
cd apps/web && npm run lint
```

Rendered QA should verify `document.documentElement.scrollWidth` does not exceed
`document.documentElement.clientWidth` at the target widths.

### Key files

- `apps/web/app/globals.css`

### What to learn next

When a route has a fixed sidebar, choose responsive breakpoints based on the
remaining content area, not just the full viewport width.

## 2026-05-26 - Connector diagnostics test hardening

### What changed

Expanded connector configuration and diagnostics tests for protocol connection
schemas, API redaction, read-only adapter fake clients, and Workbench UI flows.

### Why it matters

Connection management touches industrial systems, so the safety boundary needs
test coverage as well as implementation. These tests make sure profiles stay
schema-validated, browser responses stay redacted, adapters keep reading only
configured sources, and the operator console continues to show diagnostics
without adding writeback behavior.

### How it works

The coverage stays on the existing contracts and pages. Schema tests exercise
invalid profile shapes and forbidden raw secret fields. API tests verify CRUD,
test-connection, and redaction behavior. Adapter tests use injected fake
protocol clients/readers, and Playwright covers disabled profile creation,
diagnostics, and Tag/Source Browser inspection.

### How to run it

```bash
make api
cd apps/web
npm run dev
```

Then open `/connections`, `/protocol-diagnostics`, and `/tag-source-browser`.

### How to test it

```bash
make test
make lint
make typecheck
cd apps/web && npm test
cd apps/web && npm run lint
cd apps/web && npm run typecheck
cd apps/web && npm run test:e2e
```

### Key files

- `packages/factory-events/tests/test_connection_profile_contracts.py`
- `services/api/tests/test_connection_profiles_api.py`
- `services/ingestion/tests/test_opcua_read_only_adapter.py`
- `services/ingestion/tests/test_mqtt_read_only_adapter.py`
- `services/ingestion/tests/test_bacnet_read_only_adapter.py`
- `apps/web/tests/app-shell.test.mjs`
- `apps/web/e2e/operations-workbench-demo.spec.ts`

### What to learn next

After PR #231 lands, retarget the connector diagnostics coverage PR to `main`
and keep future connector runtime tests centered on explicit read-only behavior.

## 2026-05-25 - Tag/Source Browser

### What changed

Added a read-only Tag/Source Browser route under Protocol Operations. It shows
configured OPC-UA nodes, MQTT topics, and BACnet objects grouped by protocol and
connection, with filters for protocol, mapping status, mapped area/asset,
quality or connection status, and search text.

### Why it matters

Operators can inspect configured source references without opening connection
profile forms or exposing credential material. Mapped rows show Factory
Intelligence Platform context and link to normalized FactoryEvents when a
matching event is available.

### How it works

The server page loads existing API data in parallel: connection profiles,
process signals, equipment, areas, and events. The client workspace derives
source rows from configured protocol references, maps rows to known process
signals when possible, and keeps every control read-only.

### How to run it

Start the local API and web app, then open `/tag-source-browser`:

```bash
make api
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web && npm test
```

### What to learn next

The browser currently derives mapping state from existing connection profiles
and domain/event context. A future mapping API can replace the derivation with
explicit mapping records and richer validation reasons.

## 2026-05-25 - Protocol Diagnostics Page

### What changed

Added a Protocol Diagnostics Workbench route that shows API-backed health cards
for OPC-UA, MQTT, BACnet, the FIP API, and ingestion, plus configured
connection diagnostics and a searchable source mapping table. Follow-up UI
polish aligned the Protocol Operations pages around the same heading rhythm,
removed the visible simulator-backed demo data card, and constrained long
diagnostics tables so local test profiles do not make the page unwieldy. The
demo runbook, information architecture notes, and safety-copy tests were also
updated so they keep simulator-backed boundaries without requiring the removed
visible card.

### Why it matters

This gives operators a Demo-Factory-style diagnostics view without copying
Demo-Factory state into FIP. The page reads existing FIP API data: connection
profiles, read-only connection test results, API health, and process signals.

### How it works

The server page loads health, connection profiles, and process signals in
parallel. It then calls the existing read-only test endpoint for each configured
connection and passes those results to a small client component. The client
component summarizes protocol status cards, shows configured connection status
and readable test messages, and filters the source mapping table in the browser.

### How to run it

Start the local demo API and web app, then open `/protocol-diagnostics`:

```bash
make demo
make api
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web && npm test
cd apps/web && npm run lint
cd apps/web && npm run typecheck
cd apps/web && npm run build
cd apps/web && npm run test:e2e
```

### What to learn next

The diagnostics page currently derives source mappings from connection profile
source identifiers and `mapping_reference` values. The next learning step is a
dedicated tag/source browser backed by explicit mapping records.

## 2026-05-25 - BACnet Read-Only Adapter Foundation

### What changed

Added a read-only BACnet adapter foundation that loads enabled BACnet
connection profiles, polls configured object references through an injected
object reader, and emits normalized `process.measurement.recorded`
FactoryEvents.

### Why it matters

This completes the first foundation pass for the three protocol families in the
connection-management epic. BACnet data can now follow the same safe path as
OPC-UA and MQTT: configured source reads become FactoryEvents without adding
write operations, commandable-property changes, arbitrary object discovery, or
UI ingestion controls.

### How it works

`load_enabled_bacnet_profiles()` reads the local connection profile store and
filters to enabled BACnet profiles. `run_bacnet_read_only_adapter()` passes each
profile to a `BacnetObjectReader`, which reads only configured object
references for the configured device address, device instance, optional network
number, and polling interval. Each numeric object reading becomes a process
measurement event whose source metadata includes the profile ID, device/network
descriptor, object reference, and poll index. Unavailable devices, missing
objects, unconfigured objects, stale readings, and nonnumeric values raise clear
adapter errors.

### How to run it

The foundation is currently exercised from Python code and tests. It reads the
same local profile store used by the connection profile API and writes to the
same event store interface used by ingestion.

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_bacnet_read_only_adapter.py
```

### Key files

- `services/ingestion/factory_ingestion/bacnet_read_only_adapter.py`
- `services/ingestion/tests/test_bacnet_read_only_adapter.py`
- `services/ingestion/README.md`

### What to learn next

Add a real BACnet/IP object reader only after connector runtime orchestration,
network approval, and object mapping rules are defined. Keep BACnet writes and
commandable-property changes out of this path unless a dedicated ADR approves
them.

## 2026-05-25 - MQTT Read-Only Adapter Foundation

### What changed

Added a read-only MQTT adapter foundation that loads enabled MQTT connection
profiles, consumes configured topic filters through an injected message source,
and emits normalized `process.measurement.recorded` FactoryEvents from
Sparkplug-style JSON demo payloads.

### Why it matters

This implements the next protocol adapter step after OPC-UA while preserving
the same safety boundary: configured source reads flow into FactoryEvents, but
the adapter does not publish commands, browse arbitrary topics, perform
writeback, or add UI ingestion controls.

### How it works

`load_enabled_mqtt_profiles()` reads the local connection profile store and
filters to enabled MQTT profiles. `run_mqtt_read_only_adapter()` passes each
profile to an `MqttMessageSource`, which reads messages from the profile's
configured topic filters. The adapter validates topic filters, parses
Sparkplug-style JSON with a `metrics` array, maps numeric metrics into process
measurement events, and records the profile ID, topic, metric name, adapter
name, and poll index in source metadata. Broker-unavailable, malformed payload,
and unmapped topic states raise clear adapter errors.

### How to run it

The foundation is currently exercised from Python code and tests. It reads the
same local profile store used by the connection profile API and writes to the
same event store interface used by ingestion.

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_mqtt_read_only_adapter.py
```

### Key files

- `services/ingestion/factory_ingestion/mqtt_read_only_adapter.py`
- `services/ingestion/tests/test_mqtt_read_only_adapter.py`
- `services/ingestion/README.md`

### What to learn next

Add a real broker-backed message source once connector runtime orchestration and
secret resolution are defined, then keep publish/writeback behavior out of that
runtime unless a dedicated ADR explicitly approves it.

## 2026-05-24 - OPC-UA Read-Only Adapter Foundation

### What changed

Added a read-only OPC-UA adapter foundation that loads enabled OPC-UA connection
profiles, reads only the configured node IDs, and emits normalized
`process.measurement.recorded` FactoryEvents.

### Why it matters

This is the first protocol adapter step after connection profile management. It
proves the safe data path from configured OPC-UA source reads into the existing
FactoryEvent ingestion boundary without adding browse-all-tags behavior,
industrial writeback, or UI ingestion controls.

### How it works

`load_enabled_opcua_profiles()` reads the local connection profile store and
filters to enabled OPC-UA profiles. `run_opcua_read_only_adapter()` passes each
profile to an `OpcUaNodeReader`, which is constrained to the profile's
configured `opcua.node_ids`. Each numeric node value becomes a
`process.measurement.recorded` event whose source metadata includes the profile
ID, node ID, and poll index. Unavailable endpoints and bad configured nodes
raise clear adapter errors.

### How to run it

The foundation is currently exercised from Python code and tests. It reads the
same local profile store used by the connection profile API and writes to the
same event store interface used by ingestion.

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_opcua_read_only_adapter.py
```

### Key files

- `services/ingestion/factory_ingestion/opcua_read_only_adapter.py`
- `services/ingestion/tests/test_opcua_read_only_adapter.py`
- `services/ingestion/README.md`

### What to learn next

Add explicit tag/source mapping lookup so `mapping_reference` can provide site,
line, asset, unit, and signal metadata instead of adapter defaults.

## 2026-05-24 - Connections Workbench page

### What changed

Added the Operations Workbench Connections page for defining OPC-UA, MQTT, and
BACnet connection profiles. The page now presents a simple Connections title, a
plus button, and a connections table with connection display name and status.
The plus button opens the profile definition modal for new profiles, and
selecting a connection display name link opens the same modal with the selected
profile values prefilled.
The modal includes protocol-specific controls, reference-only credential fields,
disabled/enabled state, current health state, client-side validation errors,
and a read-only test connection action remains available from the table.

### Why it matters

Connection management is the safe front door for future production-oriented
protocol adapters. This page lets a contributor rehearse profile creation and
diagnostic testing without starting ingestion, writing tags, publishing
commands, or claiming production readiness.

### How it works

`/connections` loads redacted profiles from the existing connection profile API
and passes them to a client-side workspace. The table is the default page
surface. Opening the modal from the plus button starts a new
`ProtocolConnectionProfile`; opening it from a display-name button maps the
selected profile back into form state. Create and update actions call
`POST /connection-profiles` or `PUT /connection-profiles/{profile_id}`. The
table test action calls `POST /connection-profiles/{profile_id}/test`, then
displays the structured read-only diagnostic status returned by the API.

### How to run it

```bash
make api
cd apps/web
npm run dev
```

Open:

```text
http://127.0.0.1:3000/connections
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
npm run build
npm run test:e2e
```

### Key files

- `apps/web/app/connections/page.tsx`
- `apps/web/app/connections/connections-workspace.tsx`
- `apps/web/lib/api-client.ts`
- `apps/web/e2e/operations-workbench-demo.spec.ts`
- `apps/web/tests/app-shell.test.mjs`

### What to learn next

Use the same redacted profile and test-result contracts when building the
Protocol Diagnostics page. Keep actual adapter sessions, ingestion start, tag
source browsing, and industrial writeback out of this UI until their dedicated
issues define and test those boundaries.

## 2026-05-23 - Production protocol connector ADR

### What changed

Added ADR 0002 for the production protocol connector architecture and safety
boundary. The ADR defines a read-only-by-default approach for OPC-UA, MQTT, and
BACnet connection management before schema, API, adapter, or Workbench UI work
starts.

### Why it matters

Production protocol connections may point at real industrial networks, so the
project needs a clear boundary before implementation. The ADR keeps connector
work focused on safe source reads, secret redaction, normalized FactoryEvents,
auditable diagnostics, and explicit non-goals for writeback or production
validation claims.

### How it works

Connection profiles will be backend-owned, validated before use, and redacted in
browser-facing responses. Test connection behavior is limited to read-only
diagnostics, and connector output must flow through ingestion and the shared
FactoryEvent contracts before downstream services consume it.

### How to run it

Read the ADR at:

```text
docs/decisions/0002-production-protocol-connector-architecture.md
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_production_connector_adr_docs.py
```

### Key files

- `docs/decisions/0002-production-protocol-connector-architecture.md`
- `docs/decisions/README.md`
- `services/simulator/tests/test_production_connector_adr_docs.py`

### What to learn next

Use the ADR to implement the shared connection profile schema without adding
protocol adapter behavior, UI forms, or writeback controls before the safety
boundary is covered by tests.

## 2026-05-23 - Protocol connection profile schema

### What changed

Added the shared `ProtocolConnectionProfile` contract for OPC-UA, MQTT, and
BACnet connection definitions. The change includes protocol-specific config
blocks, acquisition settings, secret/certificate references, protocol fixtures,
and contract tests for valid profiles, invalid protocol combinations, and
redacted serialization.

### Why it matters

Connection management needs a stable contract before API storage, test
connection routes, adapters, or Workbench forms are built. This keeps later work
small and makes the safety boundary testable without opening real industrial
connections.

### How it works

A profile carries common metadata such as `id`, `name`, `protocol`, `enabled`,
`endpoint`, `mapping_reference`, `health_state`, and UTC timestamps. Exactly one
protocol block must match the selected protocol. Secret and certificate fields
store references only, and strict validation rejects raw credential-shaped
payloads.

### How to run it

Use the schema from the shared package:

```python
from factory_events import validate_connection_profile
```

Fixtures live under:

```text
packages/test-fixtures/valid-connection-profiles/
```

### How to test it

```bash
.venv/bin/python -m pytest packages/factory-events/tests/test_connection_profile_contracts.py
make test-contract
```

### Key files

- `packages/factory-events/factory_events/connection_profiles.py`
- `packages/factory-events/tests/test_connection_profile_contracts.py`
- `packages/test-fixtures/valid-connection-profiles/`
- `docs/DATA_CONTRACTS.md`

### What to learn next

Use this contract to implement the connection profile API and storage layer
without adding adapter polling, tag browsing, or industrial writeback behavior.

## 2026-05-23 - Connection profile API and storage

### What changed

Added local JSON-backed API endpoints for creating, listing, reading, updating,
disabling, and deleting protocol connection profiles. The API validates request
bodies with the shared `ProtocolConnectionProfile` schema and redacts secret and
certificate reference names before returning browser-facing responses.

### Why it matters

The Workbench and future connector diagnostics need a backend-owned source of
truth for OPC-UA, MQTT, and BACnet profile definitions. This step adds that
source of truth without starting protocol ingestion or adding any industrial
writeback path.

### How it works

`ConnectionProfileStore` persists validated profiles to
`.local/storage/connection_profiles.json` by default. API responses keep the
profile shape useful for the browser but replace reference names with
`configured` and `purpose` metadata. Create/update requests fail validation
before storage if they do not satisfy the shared schema.

### How to run it

```bash
make api
```

Use `FACTORY_CONNECTION_PROFILES_STORE` to point the API at a different local
JSON profile store when testing.

### How to test it

```bash
.venv/bin/python -m pytest services/api/tests/test_connection_profiles_api.py
make test-integration
```

### Key files

- `services/api/factory_api/connection_profiles.py`
- `services/api/factory_api/main.py`
- `services/api/tests/test_connection_profiles_api.py`
- `services/api/README.md`

### What to learn next

Use the stored profile contract to build the read-only test-connection API.
Keep actual protocol polling, subscription workers, and tag browsing separate
until the test-connection boundary is implemented and tested.

## 2026-05-23 - Read-only connection test API

### What changed

Added `POST /connection-profiles/{profile_id}/test` for read-only connection
diagnostics over stored OPC-UA, MQTT, and BACnet profiles. The endpoint returns
status, timing, readable messages, and protocol-specific diagnostic details.

### Why it matters

Operators need to verify a configured source before any adapter or ingestion
worker is introduced. This step proves the backend contract and response shape
without opening live protocol sessions, publishing messages, writing tags, or
starting ingestion.

### How it works

The endpoint reads the stored profile data, validates it with the shared schema,
skips disabled profiles, and uses deterministic fake protocol clients for
success and unreachable-target behavior. Results are redacted so credentials,
tokens, private keys, certificate bodies, and configured reference names are not
returned to the browser.

### How to run it

```bash
make api
```

Create a profile with `POST /connection-profiles`, then call:

```text
POST /connection-profiles/{profile_id}/test
```

### How to test it

```bash
.venv/bin/python -m pytest services/api/tests/test_connection_profiles_api.py
make test-integration
```

### Key files

- `services/api/factory_api/connection_tests.py`
- `services/api/factory_api/connection_profiles.py`
- `services/api/factory_api/main.py`
- `services/api/tests/test_connection_profiles_api.py`

### What to learn next

Use this diagnostic response shape when building protocol diagnostics UI. Keep
live adapter implementations and tag/source browsing in their own scoped issues.

## 2026-05-23 - Operator-console Workbench shell

### What changed

Reshaped the Workbench shell into a denser operator-console layout with a
persistent sidebar, grouped Sentinel navigation, planned protocol-operation
slots, and a sidebar-embedded status strip for demo mode, API target, read-only
diagnostics, and disabled writeback. The shell no longer uses a horizontal top
bar. The shell palette now mirrors Demo Factory more closely: pale steel
workspace background, dark industrial navigation, white panels, teal
operational accents, amber warning states, and red danger states.

### Why it matters

The manufacturer demo direction needs the Workbench to feel closer to the
Demo-Factory operator console while keeping the existing Process Sentinel flow
available. The visible protocol slots establish the future Connections,
Protocol Diagnostics, and Tag/Source Browser surfaces without implementing
their pages or controls in this issue. Matching the sibling demo palette helps
the two apps feel like related parts of the same Open Factory Initiative demo
system without changing backend behavior.

### How it works

`app/layout.tsx` owns the shared shell. Existing Sentinel routes still render in
`#main-content`; the sidebar wraps existing links, non-clickable planned
protocol slots, and the compact status strip. The status strip is static shell
context, so it does not start protocol clients or expose writeback actions.
Shared CSS variables in `app/globals.css` carry the Demo Factory-inspired
palette through the shell, badges, panels, forms, and timeline states.

### How to run it

```bash
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
npm run build
```

### Key files

- `apps/web/app/layout.tsx`
- `apps/web/app/globals.css`
- `apps/web/tests/app-shell.test.mjs`
- `apps/web/e2e/operations-workbench-demo.spec.ts`

### What to learn next

Use the sidebar slots as anchors for the dedicated Connections, Protocol
Diagnostics, and Tag/Source Browser issues. Keep production writeback controls
out of the Workbench unless a future governed-action issue explicitly designs
and tests them.

## 2026-05-23 - OPC UA demo ingestion worker

### What changed

Added a demo-only OPC UA ingestion worker that polls the local OPC UA simulator
and writes normalized FactoryEvents to a JSONL event store.

### Why it matters

The demo OPC UA server can now feed the existing ingestion and Process Sentinel
path without adding a production OPC UA connector or browse-all-tags framework.

### How it works

The worker reads the configured demo namespace tags, builds work-order, batch,
process measurement, and quality measurement events, validates them through the
shared FactoryEvent models, and stores them with the existing `JsonlEventStore`.
The default six one-second polls are sized for local demo use without flooding
storage.

### How to run it

```bash
docker compose -f infra/docker/docker-compose.yml up --build opcua-simulator
make opcua-demo-ingest
```

### How to test it

```bash
.venv/bin/python -m pytest services/ingestion/tests/test_opcua_demo_worker.py
```

### Key files

- `services/ingestion/factory_ingestion/opcua_demo_worker.py`
- `services/ingestion/tests/test_opcua_demo_worker.py`
- `services/ingestion/README.md`
- `Makefile`

### What to learn next

Use the worker output as the source for a future demo smoke test that runs the
OPC UA simulator, polls values, and then runs Process Sentinel over the accepted
event store.

## 2026-05-22 - OPC UA demo drift controls

### What changed

Added deterministic drift mode to the OPC UA demo simulator. The server now
starts in normal mode, exposes a demo-only `StartDrift` method, handles repeated
start calls safely, and exposes a `ResetDemo` method that returns values and
state tags to normal mode.

### Why it matters

The manufacturer demo can show the moment drift begins instead of starting with
an already-drifting signal. This keeps the OPC UA source simulator interactive
without introducing production writeback or arbitrary tag commands.

### How it works

The `StartDrift` method sets `drift_active=true`, changes `scenario` to
`fill_weight_drift_demo_gradual_drift`, and advances deterministic fill-weight,
nozzle-pressure, and final-fill-weight values once per second. `ResetDemo`
restores normal-mode values and state.

### How to run it

```bash
docker compose -f infra/docker/docker-compose.yml up --build opcua-simulator
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_opcua_demo_server.py
```

### Key files

- `services/simulator/factory_simulator/opcua_demo.py`
- `services/simulator/factory_simulator/opcua_server.py`
- `services/simulator/tests/test_opcua_demo_server.py`
- `services/simulator/README.md`
- `docs/demo/OPC_UA_DEMO_NAMESPACE.md`

### What to learn next

Use the explicit demo methods from a future UI or smoke-test control path, while
keeping production command modeling, security, and writeback out of this demo
slice.

## 2026-05-22 - Dockerized OPC UA demo simulator

### What changed

Added a Docker Compose service for a local OPC UA demo simulator. The service
starts in normal mode and exposes the manufacturer-demo site, line,
filler/checkweigher assets, process tags, and demo state tags.

### Why it matters

The manufacturer demo can now show an OPC UA-style local source without
connecting to a real plant or implying production connector readiness.

### How it works

The simulator uses a small static namespace for `fill_weight`,
`filler_nozzle_pressure`, `line_speed`, `scenario`, and `drift_active`.
Docker Compose builds the service from the repo and exposes
`opc.tcp://localhost:4840/ofi/demo`.

### How to run it

```bash
docker compose -f infra/docker/docker-compose.yml up --build opcua-simulator
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_opcua_demo_server.py
docker compose -f infra/docker/docker-compose.yml config
```

### Key files

- `services/simulator/factory_simulator/opcua_demo.py`
- `services/simulator/factory_simulator/opcua_server.py`
- `infra/docker/docker-compose.yml`
- `infra/docker/opcua-simulator.Dockerfile`
- `services/simulator/tests/test_opcua_demo_server.py`
- `services/simulator/README.md`

### What to learn next

Use this read-only demo server as the source for a future ingestion adapter or
smoke test, keeping production security, certificates, and connector framework
work in separate issues.

## 2026-05-22 - OPC UA demo namespace contract

### What changed

Added an intentionally small OPC UA-style namespace and data-contract reference
for the manufacturer demo. The doc defines context nodes, process and quality
tag names, node IDs, units, normal ranges, drift behavior, and example mapped
FactoryEvent payloads for the fill-weight drift scenario.

### Why it matters

The demo now has a clear bridge between future OPC UA simulator tags and the
existing FactoryEvent contracts without expanding into production namespace
browsing, connector configuration, or autonomous factory actions.

### How it works

The namespace mirrors the existing `fill_weight_drift_demo` scenario:
`filler_f_201.fill_weight` and `filler_f_201.filler_nozzle_pressure` map to
process measurement events, while `checkweigher_cw_201.final_fill_weight` maps
to the inline quality marker. Context nodes provide site, line, work order,
batch, and product identifiers for Process Sentinel and the demo talk track.

### How to run it

```bash
make demo
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_opc_ua_demo_namespace_docs.py
```

### Key files

- `docs/demo/OPC_UA_DEMO_NAMESPACE.md`
- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `services/simulator/tests/test_opc_ua_demo_namespace_docs.py`

### What to learn next

Use this namespace as the source for the future demo OPC UA simulator or adapter
issue, keeping the first implementation read-only and aligned with the current
FactoryEvent payloads.

## 2026-05-22 - Demo-safe copy guidelines

### What changed

Added durable demo-safe terminology and UI copy guidelines for the Operations
Workbench and manufacturer demo. The guidelines define approved terms, claims
to avoid, recommendation copy rules, evidence/causality rules, compliance
language boundaries, and sample microcopy for key Workbench states.

### Why it matters

The simulator-backed demo needs to be credible to quality, process,
manufacturing, plant, and controls stakeholders without overclaiming root cause,
production readiness, autonomous action, real plant integration, or compliance
status. A shared copy reference keeps UI, runbooks, and governed action language
aligned as contributors polish the demo.

### How it works

The new doc lives under `docs/demo/` and is linked from the manufacturer
runbook, Workbench runbook, user journey, information architecture doc, and
governed actions doc. A regression test verifies the approved terminology,
claims to avoid, sample microcopy coverage, alignment links, and key safe-copy
phrases in the current Workbench UI files.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_demo_safe_copy_guidelines_docs.py
```

### Key files

- `docs/demo/DEMO_SAFE_COPY_GUIDELINES.md`
- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md`
- `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md`
- `docs/GOVERNED_ACTIONS.md`
- `services/simulator/tests/test_demo_safe_copy_guidelines_docs.py`

### What to learn next

Use the guidelines when reviewing empty states, error states, recommendation
copy, RCA/CAPA draft language, and any future API-presented demo strings.

## 2026-05-22 - Operations Workbench information architecture

### What changed

Added a minimum Operations Workbench information architecture document for the
manufacturer-facing Process Sentinel demo. It defines the route/page structure,
page purpose, primary and secondary actions, API/data dependencies, page states,
demo copy, and accessibility considerations for the current Workbench flow.

### Why it matters

The Workbench should support the 8-10 minute investigation talk track without
turning into a production enterprise product. The IA document confirms that the
Evidence Timeline stays embedded in Detection Detail, Demo Runbook/Help remains
documentation-only, and production IA, auth/RBAC, integration configuration, and
AI/model platform screens stay out of demo-critical scope.

### How it works

The new doc lives under `docs/demo/` and links from the Workbench runbook and
manufacturer journey map. A documentation regression test verifies the IA doc is
linked, matches the current app route labels, covers the required pages and page
states, records the embedded-evidence and docs-only-help decisions, and rejects
non-demo-critical scope.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_operations_workbench_ia_docs.py
```

### Key files

- `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md`
- `services/simulator/tests/test_operations_workbench_ia_docs.py`

### What to learn next

Use the IA document as the source for small follow-up UI issues around page
labels, accessibility, state handling, or optional help panels without adding
new API scope silently.

## 2026-05-22 - Manufacturer demo user journey

### What changed

Added a screen-by-screen manufacturer demo user journey for the Operations
Workbench. The document maps the demo from Overview through RCA/CAPA Draft and
the closing manufacturer summary, with user goals, required components, API
data, safety language, risks to avoid, and success criteria for each step.

### Why it matters

The manufacturer demo should stay focused on the Process Sentinel vertical
slice. A journey map gives contributors and presenters a shared reference for
what each screen must prove without expanding into auth/RBAC, real plant
integrations, production validation, or AI/model platform work.

### How it works

The new doc lives under `docs/demo/` and links from the existing manufacturer
and Workbench runbooks. A documentation regression test verifies that the screen
map exists, is linked, covers the required screens, names the relevant
components and API dependencies, and preserves the simulator-backed,
human-reviewed safety boundaries.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_manufacturer_demo_user_journey_docs.py
```

### Key files

- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md`
- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `services/simulator/tests/test_manufacturer_demo_user_journey_docs.py`

### What to learn next

Use the screen map to review upcoming Workbench IA, copy, loading/error state,
and accessibility issues without changing the demo-critical MVP boundary.

## 2026-05-21 - Recommendation audit read support

### What changed

Added issue-specific coverage and Workbench client support for reading a
recommendation's stored decision history and local audit events. The web API
client now exposes typed decision and audit read methods, and the docs describe
the read endpoints as a simulator-backed demo audit trail.

### Why it matters

The Workbench should be able to show persisted governed decision evidence later
without relying only on the immediate POST response. Keeping this explicitly
demo-scoped avoids implying production validation, electronic signatures, or
external QMS/MES writeback.

### How it works

FastAPI serves `GET /recommendations/{recommendation_id}/decisions` and
`GET /recommendations/{recommendation_id}/audit` from the local Sentinel state
store. The tests now cover empty history, found history with reviewer, decision,
reason, timestamp, recommendation ID, and audit metadata, and missing
recommendation errors.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
.venv/bin/python -m pytest services/api/tests/test_api.py
cd apps/web
npm test
```

### Key files

- `services/api/tests/test_api.py`
- `apps/web/lib/api-client.ts`
- `apps/web/tests/api-client.test.mjs`
- `services/api/README.md`
- `apps/web/README.md`

### What to learn next

Use the read endpoints in the recommendation review page so the UI can reload
decision and audit history from persisted local demo state.

## 2026-05-21 - Governed recommendation lifecycle

### What changed

Added terminal-state protection for governed recommendation decisions, status
filtering for recommendation lists, and API-readable decision and audit records.
The API can now show pending recommendations with `status=needs_review`,
completed recommendations with terminal statuses such as `approved`, and the
local decision/audit history for a selected recommendation.

### Why it matters

The governed recommendation workflow should be human-reviewed and auditable.
Blocking repeat decisions keeps the MVP demo trail clear: one reviewer decision
updates recommendation state and writes exactly one local approval decision plus
one local audit event.

### How it works

Process Sentinel still creates `needs_review` recommendations linked to evidence
IDs. The state store updates a recommendation only if it is not already in a
terminal state, appends an approval decision, and appends an audit event with
before/after status and reason details. FastAPI exposes filtered
recommendations, decision history, and audit history.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
.venv/bin/python -m pytest services/process-sentinel/tests/test_governed_recommendations.py services/api/tests/test_api.py
```

### Key files

- `services/process-sentinel/process_sentinel/models.py`
- `services/process-sentinel/process_sentinel/storage.py`
- `services/process-sentinel/tests/test_governed_recommendations.py`
- `services/api/factory_api/main.py`
- `services/api/tests/test_api.py`
- `docs/GOVERNED_ACTIONS.md`

### What to learn next

Use the audit read endpoint in the Workbench so decision feedback can be
reloaded from persisted local state instead of only from the POST response.

## 2026-05-21 - Operations Workbench evidence context

### What changed

Updated the Operations Workbench evidence timeline to display evidence severity,
related assets, related batches, related work orders, relevance score, and
source event IDs. Added a Workbench-specific demo runbook and linked it from
the root README, web README, and manufacturer demo runbook.

### Why it matters

The Workbench is the visible manufacturer demo surface. Showing the factory
context on each evidence item helps reviewers understand what asset, batch, and
work order the finding touches without leaving the detection detail page.

### How it works

The frontend API client now models the evidence context fields returned by the
FastAPI backend. The detection detail page renders those fields inside each
timeline item, while the new runbook gives contributors a screen-by-screen
browser checklist for the local simulator-backed demo.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
cd ../..
make test-e2e
```

### Key files

- `apps/web/app/detections/[detectionId]/page.tsx`
- `apps/web/lib/api-client.ts`
- `apps/web/tests/app-shell.test.mjs`
- `apps/web/e2e/operations-workbench-demo.spec.ts`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`

### What to learn next

Use the displayed source event IDs as the basis for a future drilldown from
evidence timeline rows to the raw unified factory events.

## 2026-05-20 - Evidence timeline context indicators

### What changed

Added explicit severity and source-event context fields to Process Sentinel
evidence items. Evidence timeline API responses now include related asset,
batch, and work order IDs alongside the existing timestamps, readable titles,
descriptions, source event IDs, and relevance scores.

### Why it matters

The evidence timeline should explain why a finding exists and what factory
context it touches. Keeping context on each evidence item lets the Workbench
show a readable timeline without breaking traceability back to unified factory
events.

### How it works

Process Sentinel still builds detections from deterministic simulator events.
When it creates each evidence item, it copies severity from the detection and
derives related asset, batch, and work order IDs from the linked source events.
The API returns those fields from the stored evidence timeline.

### How to run it

```bash
make simulate SCENARIO=fill_weight_drift_demo
make ingest INPUT=.local/events/fill_weight_drift_demo.jsonl
make sentinel-run
make api
```

### How to test it

```bash
.venv/bin/python -m pytest services/process-sentinel/tests services/api/tests/test_api.py
```

### Key files

- `services/process-sentinel/process_sentinel/models.py`
- `services/process-sentinel/process_sentinel/rules.py`
- `services/process-sentinel/tests/test_rules.py`
- `services/api/tests/test_api.py`
- `docs/EVIDENCE_TIMELINE_API_CONTRACT.md`

### What to learn next

Use the source event IDs to build UI drilldown from evidence timeline rows to
the raw unified factory events behind each finding.

## 2026-05-19 - Simulator usage documentation

### What changed

Expanded the simulator documentation with available scenarios, recommended
`make simulate` usage, direct CLI usage, seed behavior, JSONL output format,
default paths, example commands, and the handoff from simulator output to
ingestion and Process Sentinel.

### Why it matters

Contributors need to generate realistic local data without reading simulator
code first. Clear docs make the simulator useful for onboarding, tests, demos,
issue reproduction, and the full Process Sentinel MVP workflow.

### How it works

The simulator writes Factory Event JSONL files under `.local/events/`. Ingestion
reads that JSONL path, validates each line through the shared contracts, writes
accepted events to `.local/storage/events.jsonl`, and leaves invalid records in
the dead-letter file.

### How to run it

```bash
make simulate SCENARIO=gradual_drift OUTPUT=.local/events/gradual_drift.jsonl
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
```

### How to test it

```bash
make docs
make simulate SCENARIO=normal OUTPUT=/private/tmp/fip-docs-normal.jsonl
make ingest INPUT=/private/tmp/fip-docs-normal.jsonl
make test
```

### Key files

- `services/simulator/README.md`
- `README.md`

### What to learn next

Use the documented simulator-to-ingestion workflow as the starting point for
future Process Sentinel walkthroughs and e2e tests.

## 2026-05-18 - Simulator scenario regression tests

### What changed

Added simulator regression tests that cover every current generated scenario for
expected event counts, process and quality timing, schema validity, stable event
identity, deterministic metadata, and sudden excursion signal behavior.

### Why it matters

The simulator is the source of local MVP data. Strong scenario tests protect the
ingestion and Process Sentinel workflow from accidental changes to event shape,
timing, determinism, or scenario-specific signal patterns.

### How it works

The tests generate each scenario with fixed seeds and counts, validate every
event through the shared Factory Event schema, check the expected two process
events plus periodic quality checks, and assert that sudden excursion pressure
spikes are bounded to the excursion window.

### How to run it

```bash
make test-unit
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### Key files

- `services/simulator/tests/test_simulator.py`

### What to learn next

Use these scenario guarantees when writing ingestion and Process Sentinel
regression tests that depend on specific simulator event timing.

## 2026-05-18 - Simulator CLI command

### What changed

Refined the simulator CLI so it supports scenario name, output path, seed,
event count, and duration-style sample count. Added CLI tests for normal output,
gradual drift output, invalid scenario errors, JSONL file creation, and schema
validation.

### Why it matters

Contributors need a simple command to generate local simulator data for tests,
demos, and debugging without writing Python code. Clear CLI behavior also makes
future onboarding and issue reproduction easier.

### How it works

The CLI parses arguments with `argparse`, calls the existing deterministic
simulator generator, creates the output directory, writes one Factory Event JSON
object per line, and prints a summary of the generated stream.

### How to run it

```bash
make simulate SCENARIO=gradual_drift SEED=42 OUTPUT=.local/events/gradual_drift.jsonl
make simulate SCENARIO=normal SEED=42 COUNT=24 OUTPUT=.local/events/normal.jsonl
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### Key files

- `services/simulator/factory_simulator/cli.py`
- `services/simulator/tests/test_simulator.py`
- `services/simulator/README.md`

### What to learn next

Use the CLI-generated JSONL files as fixtures for ingestion and Process
Sentinel workflows.

## 2026-05-18 - Deterministic simulator seed support

### What changed

Added explicit tests proving every generated simulator scenario produces the
same event payloads for the same seed and different valid payloads for a
different seed. Documented simulator seed usage for reproducible demos, tests,
and issue debugging.

### Why it matters

Deterministic simulator output lets contributors reproduce failures exactly.
That is important for debugging ingestion, Process Sentinel rules, evidence
generation, and future demo walkthroughs without relying on real factory data.

### How it works

The simulator passes the requested seed into a local `Random` instance for each
generation run. Event IDs and timestamps stay stable for a scenario and count,
while seeded noise controls process and quality values.

### How to run it

```bash
make simulate SCENARIO=gradual_drift OUTPUT=.local/events/gradual_drift.jsonl
make simulate SCENARIO=gradual_drift SEED=43 OUTPUT=.local/events/gradual_drift_seed_43.jsonl
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### Key files

- `services/simulator/tests/test_simulator.py`
- `services/simulator/README.md`

### What to learn next

Use fixed seeds in integration tests whenever a scenario output needs to be
compared across ingestion, detection, and evidence-generation steps.

## 2026-05-18 - Gradual drift simulator scenario

### What changed

Made the gradual drift generator use the scenario definition's baseline values,
noise bands, and drift rates. Added tests that prove the scenario has a stable
baseline period, a visible upward drift, a delayed failing quality marker, and
valid Factory Event payloads.

### Why it matters

Process Sentinel needs a deterministic drift dataset where process evidence
appears before the quality concern. That lets contributors test early warning,
evidence timeline, and investigation behavior without real factory data.

### How it works

The first eight samples remain at baseline with bounded noise. After that, fill
weight and nozzle pressure increase by their configured `drift_per_step` values.
Quality checks are emitted every third sample, and the first failing quality
event appears only after the process drift has had time to develop.

### How to run it

```bash
make simulate SCENARIO=gradual_drift OUTPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### Key files

- `services/simulator/factory_simulator/generator.py`
- `services/simulator/tests/test_simulator.py`
- `services/simulator/README.md`

### What to learn next

Use the gradual drift JSONL output to verify ingestion compatibility and
Process Sentinel evidence generation in a follow-up task.

## 2026-05-18 - Normal operation simulator scenario

### What changed

Added focused validation for the simulator's `normal` scenario and documented
the normal-operation CLI command. Process measurement events now include their
configured normal limits and target values, and quality events use the scenario
quality marker specification.

### Why it matters

The normal scenario is the clean baseline for testing ingestion, schema
validation, and Process Sentinel behavior when no quality drift should be
detected. Keeping the generated events self-describing makes later tests easier
to understand.

### How it works

The simulator reads the `normal` scenario definition, generates two process
measurements per sample, and emits an inline quality check every third sample.
With a fixed seed, the same count always produces the same JSONL-ready Factory
Event payloads, and all normal values stay inside the configured ranges.

### How to run it

```bash
make simulate SCENARIO=normal OUTPUT=.local/events/normal.jsonl
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### Key files

- `services/simulator/factory_simulator/generator.py`
- `services/simulator/tests/test_simulator.py`
- `services/simulator/README.md`

### What to learn next

Use the normal JSONL output as a baseline fixture for ingestion and Process
Sentinel tests that assert no drift detections are created.

## 2026-05-09 - First Process Sentinel MVP skeleton

### What changed

Added the first executable backend skeleton: shared factory event contracts,
deterministic simulator scenarios, ingestion validation with dead-letter
handling, Process Sentinel drift rules, FastAPI query/review endpoints, local
developer commands, Docker PostgreSQL config, and backend tests.

### Why it matters

This creates a narrow vertical slice that contributors can run locally without
connecting to real industrial systems. It proves the platform shape before the
web workbench and real connectors are added.

### How it works

The simulator emits normalized event envelopes. Ingestion validates each event
against `packages/factory-events`, stores accepted events in `.local/`, and
writes invalid events to a dead-letter file. Process Sentinel reads the accepted
events, creates detections with evidence and recommendations, and the API serves
that state for review. Approval, rejection, and deferral update demo state and
write audit records.

### How to run it

```bash
make setup
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
make api
```

### How to test it

```bash
make test
make lint
make typecheck
```

### Key files

- `packages/factory-events/factory_events/models.py`
- `services/simulator/factory_simulator/generator.py`
- `services/ingestion/factory_ingestion/ingest.py`
- `services/process-sentinel/process_sentinel/rules.py`
- `services/api/factory_api/main.py`
- `Makefile`

### What to learn next

Build the first web workbench screen over the real API state, then add a
Playwright e2e test for the simulator-to-approval workflow.

## 2026-05-09 - Post-implementation skeleton audit

### What changed

Reviewed the initial repository foundation against the architecture, MVP scope,
testing, learning-mode, README, planning, and code-review docs. Applied small
reliability fixes only: formatted the Python code, made the API not-found
response match the documented `{"error": ...}` envelope, added a regression test
for that contract, and split the FastAPI startup commands into `make api` and
`make api-reload`.

### Why it matters

The first skeleton is the base that later milestones build on. Keeping setup,
tests, and API contracts reliable now prevents contributors from learning the
wrong workflow or depending on accidental response shapes.

### How it works

The current platform skeleton still follows the simulator-backed path. The
simulator writes normalized event JSONL, ingestion validates those events through
`packages/factory-events` and stores accepted records, Process Sentinel reads the
stored events to create detections, evidence, and recommendations, and FastAPI
serves that state. Human review endpoints update recommendation state and append
approval/audit records; they do not perform industrial writeback.

### How to run it

```bash
make setup
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
make api
```

Use `make api-reload` when local file watching is useful during development.

### How to test it

```bash
.venv/bin/python -m ruff format --check packages services
make lint
make typecheck
make test
make test-unit
make test-integration
make test-contract
make test-e2e
```

`make test-e2e` is still an intentional placeholder until the web workbench is
implemented.

### Key files

- `Makefile`
- `README.md`
- `docs/DEVELOPMENT.md`
- `services/api/factory_api/main.py`
- `services/api/tests/test_api.py`

### What to learn next

The next narrow implementation step should be the shared event contract
milestone: tighten schema fixtures and contract documentation before adding more
simulator or UI behavior.

## 2026-05-11 - Local contributor readiness pass

### What changed

Updated the README with a clearer local setup path and added
`DEVELOPMENT_STATUS.md` to show what works, what is incomplete, and which
commands new contributors should run.

### Why it matters

New contributors need an honest path through the current skeleton. The project
has runnable backend pieces, but the web workbench and e2e flow are not ready
yet, so the docs should make that boundary explicit.

### How it works

The default development flow remains JSONL-backed: simulator output is written
to `.local/`, ingestion validates it, Process Sentinel produces state files, and
FastAPI reads those files for local API responses. Docker Compose is available
for the PostgreSQL service, but it is not required for the default skeleton run.

### How to run it

```bash
make setup
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
make api
```

### How to test it

```bash
make lint
make typecheck
make test
make test-e2e
make dev-db
docker compose -f infra/docker/docker-compose.yml config
docker compose -f infra/docker/docker-compose.yml ps
```

### Key files

- `README.md`
- `DEVELOPMENT_STATUS.md`
- `.env.example`
- `infra/docker/docker-compose.yml`

### What to learn next

Use the development status file as the handoff point for the next milestone:
shared event contract hardening before building more UI or storage behavior.

## 2026-05-11 - First MVP domain model

### What changed

Added the first API-facing domain model for sites, areas, equipment, process
signals, batches, quality results, deviations, alerts, and investigations. The
API now exposes read-only demo records for those objects, including an
investigation detail response that links process signals to a failed quality
result and deviation.

### Why it matters

Process Sentinel needs manufacturing context before it can explain quality
drift. This model gives future detection and UI work stable identifiers for the
site, equipment, batch, process signals, quality outcome, deviation, alert, and
investigation.

### How it works

`services/api/factory_api/domain.py` defines strict Pydantic models and
deterministic demo data. `services/api/factory_api/main.py` serves that data
through read-only endpoints. The investigation detail endpoint joins the demo
investigation to its deviation, alert, quality result, and process signals so
contributors can see the expected relationship shape without adding database
storage yet.

### How to run it

```bash
make api
```

Then open:

```text
http://127.0.0.1:8000/investigations/inv_fill_weight_drift_1001
```

### How to test it

```bash
make test
make lint
make typecheck
```

### Key files

- `services/api/factory_api/domain.py`
- `services/api/factory_api/main.py`
- `services/api/tests/test_domain.py`
- `docs/DOMAIN_MODEL.md`

### What to learn next

Connect Process Sentinel detections to these domain identifiers so drift
evidence can be shown beside the related batch, quality result, deviation, and
investigation context.

## 2026-05-12 - Base FactoryEvent schema

### What changed

Added `FactoryEvent` as the named base event envelope in the shared
`factory-events` package while keeping `EventEnvelope` available for existing
service code. The event context now supports an optional `batch_id`, and a base
event fixture demonstrates event identity, event type, UTC timestamp, source,
line and asset context, optional batch/work order references, payload, and
metadata.

### Why it matters

Simulator, ingestion, Process Sentinel, evidence, and API workflows need one
shared event contract. A named base event model makes that contract explicit and
keeps validation behavior centralized.

### How it works

`FactoryEvent` validates the common envelope, dispatches payload validation by
`event_type`, rejects unsupported event types, requires UTC timestamps, and
requires simulator events to be marked as simulated. Payload-specific models
still validate process measurements, quality measurements, detections,
recommendations, approvals, and audit events.

### How to run it

No developer workflow changed. The same simulator and ingestion commands use the
shared event contract.

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### Key files

- `packages/factory-events/factory_events/models.py`
- `packages/factory-events/tests/test_event_contracts.py`
- `packages/test-fixtures/valid-events/base_factory_event.json`
- `docs/DATA_CONTRACTS.md`

### What to learn next

Define the next event-specific contracts from epic #8, starting with process
signal and quality event fixtures that build on this base envelope.

## 2026-05-12 - Pull request template expectations

### What changed

Updated the pull request template with a linked issue section, an explicit
`Closes #issue-number` reminder, and reviewer notes. Updated the contributor
checklist to match those PR expectations.

### Why it matters

Small, reviewable pull requests need clear issue linkage, test evidence,
documentation impact, and reviewer guidance before they are merged. This keeps
open-source contribution review consistent.

### How it works

New pull requests now prompt contributors to identify the linked issue at the
top of the PR body and to call out anything reviewers should focus on. The
contributor guide mirrors that expectation in the PR checklist.

### How to run it

No runtime command is needed. GitHub applies `.github/pull_request_template.md`
when a contributor opens a pull request.

### How to test it

Open a draft pull request and confirm the template appears. For local validation
of this documentation-only change, run:

## 2026-05-12 - Baseline CI workflow hardening

### What changed

Updated the GitHub Actions CI workflow to use stable checkout, Python, and Node
actions, install backend dependencies with `make setup`, and run `make lint`,
`make typecheck`, and `make test` as explicit named steps. Updated the
contributor guide with the same local validation commands.

### Why it matters

The project foundation needs CI that mirrors contributor workflows. Clear step
names make failures easier to understand, and reusing Makefile commands keeps
local and pull-request validation aligned.

### How it works

CI runs on pull requests and pushes to `main`. The backend job sets up Python,
installs dependencies, then runs linting, type/syntax checks, and tests through
the Makefile. The frontend job remains conditional until a frontend package
exists.

### How to run it

CI runs automatically on GitHub. Locally, run:

```bash
make setup
make lint
make typecheck
make test
```

### How to test it

```bash
make lint
make typecheck
make test
```

### Key files

- `.github/pull_request_template.md`
- `.github/workflows/ci.yml`
- `CONTRIBUTING.md`

### What to learn next

Keep refining contributor workflow docs as the project adds more active checks
and review expectations. Once the web workbench exists, replace the placeholder e2e command with real
Playwright coverage and add that check to CI.

## 2026-05-12 - ADR template and process

### What changed

Added a reusable Architecture Decision Record template and a decisions README
that explains when contributors should create an ADR.

### Why it matters

The project is starting to make durable architecture choices around event
models, storage, connectors, governed actions, and validation. Recording those
decisions keeps future work aligned with the reasoning behind the platform.

### How it works

Contributors copy `docs/decisions/ADR_TEMPLATE.md` to the next numbered ADR
file, fill in the required decision sections, and submit it with the pull
request that introduces or depends on the decision. Superseded decisions stay in
place and point to the newer ADR.

### How to run it

No runtime command is needed for this documentation-only change.

### How to test it

Review the Markdown headings and links in GitHub or locally:

```bash
sed -n '1,220p' docs/decisions/ADR_TEMPLATE.md
sed -n '1,220p' docs/decisions/README.md
```

### Key files

- `docs/decisions/ADR_TEMPLATE.md`
- `docs/decisions/README.md`
- `docs/LEARNING_LOG.md`

### What to learn next

Use the ADR process for the next durable platform choice, such as storage
strategy, connector architecture, or governed action lifecycle details.

## 2026-05-12 - Contributor onboarding guide

### What changed

Expanded the contributor guide with the project mission, current repository
shape, issue types, beginner-friendly work guidance, local setup commands,
branch naming, pull request expectations, testing commands, and support paths.
Added a README link that points new contributors to the guide.

### Why it matters

New contributors need one practical entry point before they can make safe,
focused changes. The guide keeps project onboarding aligned with the current
simulator-backed Process Sentinel skeleton and the repository's review
expectations.

### How it works

`CONTRIBUTING.md` now walks contributors from project orientation through local
setup, validation, branch creation, and pull request submission. It also points
architecture decisions to the ADR process and routes questions through GitHub
Issues or Discussions.

### How to run it

No runtime command is needed for this documentation-only change.

### How to test it

Review the Markdown and verify the documented commands still match the repo:

```bash
make lint
make typecheck
make test
make test-e2e
make docs
```

### Key files

- `CONTRIBUTING.md`
- `README.md`
- `docs/LEARNING_LOG.md`

### What to learn next

Use early contributor feedback to refine issue labels, issue templates, and the
good-first-issue path as the project attracts external contributors.

## 2026-05-12 - Local setup verification

### What changed

Verified the local developer setup from a fresh local clone and tightened setup
docs where the walkthrough exposed small gaps. README now includes clone
commands, lists Git as a prerequisite, and explains that first-time dependency
installation needs PyPI access. CONTRIBUTING now carries the same setup note and
uses a generic issue branch example.

### Why it matters

The project foundation should let a new contributor clone the repo, install
dependencies, run tests, and exercise the simulator-backed MVP path without
guessing which steps are assumed.

### How it works

The verified path creates a repo-local `.venv`, installs `requirements-dev.txt`,
runs lint/typecheck/tests, generates simulator events, ingests them into local
JSONL storage, runs Process Sentinel, and starts the FastAPI API over that
local state.

### How to run it

```bash
make setup
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
make api
```

### How to test it

```bash
make help
make lint
make typecheck
make test
make test-e2e
make docs
```

### Key files

- `README.md`
- `CONTRIBUTING.md`
- `docs/LEARNING_LOG.md`

### What to learn next

Add a real docs checker and e2e workflow when the web workbench exists so the
currently documented placeholder commands can become active validation steps.

## 2026-05-14 - Batch and work order event schemas

### What changed

Added shared `BatchEvent` and `WorkOrderEvent` contracts to the factory-events
package, including typed payloads, supported production event types, valid
example fixtures, invalid example fixtures, and contract tests.

### Why it was built that way

Batch and work order context belongs in the shared event layer because multiple
services need the same production identifiers before drift detections can be
connected to affected lots, products, materials, and orders. The new models
reuse the existing `FactoryEvent` envelope instead of creating a separate event
shape.

### How data flows through it

A source adapter emits a `FactoryEvent` with a production event type such as
`production.batch.started` or `production.work_order.completed`. The shared
validator selects the matching payload model, validates required identifiers and
status values, and rejects mismatches between envelope context IDs and payload
IDs.

### How to run it

No service command is required for the schema change. Event payloads can be
validated by importing `validate_event` from `factory_events`.

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### What to learn next

Connect simulator output to these production context events so drift detections
can reference the affected batch, lot, product, and work order in the evidence
timeline.

## 2026-05-14 - Process signal event schema

### What changed

Added `ProcessSignalEvent` as the typed factory-events envelope for
`process.measurement.recorded` events. The process measurement payload now
requires a process tag name and supports optional normal operating limits plus a
target value. Valid temperature and pressure examples and invalid examples were
added to the shared fixtures.

### Why it was built that way

Process Sentinel needs one consistent contract for simulator tags and future
connector tags. Reusing the existing `FactoryEvent` envelope keeps event
identity, source metadata, UTC timestamps, line context, and validation behavior
consistent with the rest of the shared event model.

### How data flows through it

A source adapter emits a `process.measurement.recorded` event. The shared
validator selects the process measurement payload, checks the required tag name,
numeric value, engineering unit, quality value, and optional normal range, then
returns a validated `FactoryEvent` or `ProcessSignalEvent`.

### How to run it

No service command is required for the schema change. Process signal payloads
can be validated by importing `validate_event` or `ProcessSignalEvent` from
`factory_events`.

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### What to learn next

Use the process signal limits in simulator scenarios and Process Sentinel
evidence so detections can explain which tags moved outside their expected
operating range.

## 2026-05-14 - Quality event schema

### What changed

Added `QualityEvent` as the typed factory-events envelope for
`quality.measurement.recorded` events. The quality payload now represents the
quality check type, result value, result status, severity, optional
specification limits, and affected batch/work order context through the shared
event envelope.

### Why it was built that way

Process Sentinel needs a consistent quality outcome contract before it can
correlate process behavior with inspections, lab results, defects, deviations,
or outcome markers. Reusing `FactoryEvent` keeps quality observations aligned
with the shared source metadata, UTC timestamp, and line context rules.

### How data flows through it

A source adapter emits a `quality.measurement.recorded` event with a
quality-specific payload. The shared validator selects the quality payload
model, checks required fields such as `quality_check_type`, `result_status`,
and `severity`, validates optional specification limits, and returns a validated
`FactoryEvent` or `QualityEvent`.

### How to run it

No service command is required for the schema change. Quality payloads can be
validated by importing `validate_event` or `QualityEvent` from
`factory_events`.

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### What to learn next

Use richer quality event types in simulator scenarios so Process Sentinel can
show whether process drift is connected to inspections, lab results, defects,
or deviation signals.

## 2026-05-15 - Project foundation status

### What changed

Added `docs/PROJECT_FOUNDATION.md` to map the project foundation epic to the
actual repository files that satisfy it. Linked the new status page from the
README and file index, and added a direct `good first issue` query to the
contributor guide.

### How it works

The status page points new contributors to setup, issue workflow, PR
expectations, CI, templates, ADRs, and repository structure docs. It also maps
the foundation epic acceptance criteria and original child issues to the files
that now exist in the repository.

### How to run it

No runtime command is required for this documentation-only change.

### How to test it

```bash
make docs
make lint
make typecheck
make test
```

### What to learn next

Keep future foundation improvements as focused issues, such as docs checking,
more CI hardening, or web workbench onboarding once `apps/web` is implemented.

## 2026-05-15 - Factory event contract tests

### What changed

Strengthened the shared factory-events contract test suite so every valid event
fixture is checked through both the public `validate_event` API and the
implemented typed event model. The invalid fixture tests now also assert that
validation failures point to the expected field and include an actionable error
message.

### Why it was built that way

Issue #28 is a test guardrail for the existing shared contracts, not a request
to redesign the event model. Keeping the change in the contract test suite
makes simulator output, ingestion validation, and future connectors safer
without changing runtime behavior.

### How data flows through it

A fixture payload is loaded from `packages/test-fixtures`, passed into
`validate_event`, and then validated against the typed model for its event
category. Invalid fixtures follow the same public validation path and confirm
the contract reports the field that needs to be fixed.

### How to run it

No service command is required. The focused contract suite runs with:

```bash
make test-contract
```

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### What to learn next

Use these contract tests as the first check when adding new event types, then
add simulator fixtures and ingestion tests that prove those new events travel
through the MVP path correctly.

## 2026-05-15 - Example factory event payloads

### What changed

Added contributor-facing JSON examples under `examples/events` for the base
factory event envelope, process signal events, quality events, batch events,
and work order events. The contract test suite now validates those examples
through the shared event models.

### Why it was built that way

Issue #29 asks for examples that contributors can read without opening the
implementation. Keeping examples separate from test fixtures makes the public
examples easier to find while still testing them against the same contract
package used by simulator and ingestion code.

### How data flows through it

Each example follows the shared `FactoryEvent` envelope and uses a supported
event type. The contract tests load each file, call `validate_event`, and then
validate the payload against the matching typed event model when one exists.

### How to run it

No service command is required. The examples can be inspected directly in:

```text
examples/events/
```

### How to test it

```bash
make test-contract
make lint
make typecheck
make test
```

### What to learn next

Use these examples when documenting event naming conventions and when adding
future event types such as recommendation, approval, audit, and asset events.

## 2026-05-16 - Local AI and site intelligence roadmap

### What changed

Updated the roadmap and supporting product, architecture, MVP scope, governance,
and security docs to include local model gateway, SLM-first/LLM-fallback
routing, Site AI Packages, site-specific RAG, training and evaluation pipelines,
model governance, agent orchestration, and validation-aware onboarding.

### How it works

The first MVP remains simulator-backed Process Sentinel. The new AI roadmap
items are positioned as post-MVP expansion work that must stay local-first,
model-agnostic, evidence-cited, audit-friendly, and human-reviewed through
governed recommendation workflows.

### How to run it

No service command is required for this documentation-only change.

### How to test it

```bash
git diff --check
make docs
make lint
make typecheck
make test
```

### What to learn next

Turn the roadmap into focused implementation issues for the Local Model Gateway,
Site AI Package, RAG/Factory Memory, evaluation harness, and model governance
workstreams once the Process Sentinel MVP path is stable.

## 2026-05-18 - Simulator scenario definition format

### What changed

Added a typed simulator scenario definition format for the current demo
scenarios. The format captures scenario metadata, line context, assets, process
tag configuration, quality marker configuration, and output settings.

### How it works

`factory_simulator.scenarios` defines validated scenario objects for `normal`,
`gradual_drift`, and `sudden_excursion`. The simulator still emits the same
kind of deterministic factory events, but scenario names and context now come
from the shared scenario definitions instead of an ad hoc list.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
```

### How to test it

```bash
make test-unit
make lint
make typecheck
make test
```

### What to learn next

Use the scenario definitions to drive future scenario fixtures, including noisy
sensor behavior, without changing the simulator CLI contract.

## 2026-05-19 - JSONL ingestion path

### What changed

Completed the local JSONL ingestion path for simulator output. Ingestion now
checks for missing or non-file inputs before reading, rejects malformed JSON and
non-object JSONL rows into the dead-letter file, and keeps accepted/rejected
summary counts for each run.

### Why it was built that way

The first ingestion path should stay simple and reviewable: read one local file,
validate each candidate event through the shared factory event contracts, append
valid events to the local JSONL store, and preserve invalid rows for inspection.
That proves the ingestion boundary without introducing MQTT, OPC UA, Kafka, or
production streaming infrastructure.

### How data flows through it

The simulator writes one factory event per JSONL line. The ingestion CLI opens
that file, parses each non-empty line, validates the event with
`packages/factory-events`, appends accepted events to
`.local/storage/events.jsonl`, and writes rejected rows to
`.local/storage/dead_letter.jsonl` with the source line number and error.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use the accepted event store as the handoff point into Process Sentinel, then
add focused integration tests that prove detections are built from ingested
events rather than simulator objects in memory.

## 2026-05-19 - Ingestion schema validation

### What changed

Added an ingestion-facing validation wrapper around the shared factory event
schemas. Invalid incoming events now produce structured validation issues with
field paths, messages, and issue types, and those details are written into
dead-letter records.

### Why it was built that way

The shared `packages/factory-events` models remain the source of truth for
event contracts. The ingestion service only translates schema failures into
operational error details so downstream services stay protected without
duplicating validation rules.

### How data flows through it

JSONL rows are parsed into candidate event objects, passed to
`validate_incoming_event`, and validated by the shared event schemas. Valid
events continue into accepted storage. Invalid events are rejected before
storage and written to the dead-letter file with the raw row and structured
validation context.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make test-integration
make test-contract
make test
make lint
make typecheck
```

### What to learn next

Use the structured dead-letter details to build the next ingestion reporting
slice, including clearer summaries for accepted and rejected records.

## 2026-05-19 - Local accepted-event storage

### What changed

Hardened the MVP local accepted-event store. Accepted events are written to
`.local/storage/events.jsonl` as valid JSONL, invalid events are excluded from
that store, and repeated ingestion of the same deterministic simulator output no
longer appends duplicate rows for the same `event_id`.

### Why it was built that way

The MVP needs a simple handoff between ingestion, Process Sentinel, and the API
before PostgreSQL persistence is required. A local JSONL store keeps the data
easy to inspect while matching the existing simulator-first development loop.

### How data flows through it

The ingestion worker validates each candidate event and calls `JsonlEventStore`
only for accepted events. The store serializes one validated factory event per
line and skips duplicate `event_id` values so local reruns remain repeatable.
Process Sentinel and the API use the same `.local/storage/events.jsonl` path by
default.
## 2026-05-19 - Dead-letter handling for invalid events

### What changed

Expanded local dead-letter records for rejected ingestion rows. Each record now
includes the source file path, line number, rejection timestamp, top-level error,
structured validation errors, raw input text, and the parsed original payload
when JSON parsing succeeds. The ingestion summary also reports
`dead_letter_count`.

### Why it was built that way

Dead-letter handling is the traceability boundary for bad input. Keeping it as
local JSONL preserves the MVP's simulator-first workflow while giving
contributors enough context to debug malformed or schema-invalid records.

### How data flows through it

The ingestion worker reads each JSONL line, parses and validates candidate
events, appends valid events to the accepted store, and writes rejected records
to `.local/storage/dead_letter.jsonl`. Malformed JSON keeps the original text in
`raw`; schema-invalid JSON also keeps the parsed `payload` for inspection.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this accepted-event store as the stable input for the next Process Sentinel
integration tests, then defer PostgreSQL persistence and retention policy work
to later issues.
Use the dead-letter count and structured error fields as the basis for a focused
ingestion summary/reporting issue, without adding retry queues or production
message-broker dead-letter topics yet.

## 2026-05-19 - Ingestion summary output

### What changed

Added a human-readable ingestion summary to the ingestion CLI. The summary now
shows the input file, accepted event count, rejected event count,
dead-letter count, accepted output path, dead-letter output path, and a few
validation error examples when records are rejected.

### Why it was built that way

Contributors should be able to understand an ingestion run without opening the
event store or dead-letter file first. The CLI still writes the detailed data to
local JSONL files, but the terminal output now gives enough context to decide
what to inspect next.

### How data flows through it

`ingest_jsonl` validates and routes each input row, then the CLI formats the
result into a summary. When rejected records exist, the CLI reads the first few
dead-letter records and includes their line number and useful error detail in
the summary.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use the summary output as the contributor-facing surface for future ingestion
reporting work, while keeping retry queues, broker topics, and UI reporting for
later scoped issues.

## 2026-05-19 - Ingestion integration tests

### What changed

Added integration tests for the simulator-to-ingestion file path. The tests use
deterministic simulator-generated events, run them through the ingestion CLI,
verify accepted events are stored, verify invalid events go to dead-letter
storage, and assert the ingestion summary counts are correct.

### Why it was built that way

This keeps the test focused on the MVP boundary between the simulator and
ingestion worker without adding real connectors, databases, or message brokers.
Using `tmp_path` keeps test output isolated from developer `.local/` data.

### How data flows through it

The simulator produces valid factory event objects, the test writes them as
JSONL input, the ingestion CLI validates each row, accepted events are persisted
to a temporary JSONL store, and rejected records are written to a temporary
dead-letter file with useful error context.

### How to run it

```bash
make test-integration
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this integration coverage as the base for the next Process Sentinel tests
that consume ingested events from local storage.

## 2026-05-19 - Local ingestion workflow documentation

### What changed

Expanded the ingestion service README with the full local
simulator-to-ingestion workflow, default generated file paths, accepted-event
and dead-letter inspection commands, reset commands, and troubleshooting notes.

### Why it was built that way

Issue #45 is documentation-focused, so the smallest useful change is a
contributor-facing guide near the ingestion service instead of new runtime
behavior. The guide uses the existing Makefile defaults so contributors can
copy commands directly from the docs.

### How data flows through it

The simulator writes JSONL events under `.local/events/`, ingestion validates
each line through the shared factory event contracts, accepted records are
appended to `.local/storage/events.jsonl`, and invalid records are written to
`.local/storage/dead_letter.jsonl` with structured error details.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
```

### How to test it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make docs
git diff --check
```

### What to learn next

Use the documented local ingestion workflow as the contributor baseline for the
next storage, Process Sentinel, or API documentation tasks.

## 2026-05-19 - Shared event model epic completion

### What changed

Completed the remaining shared event model gaps by adding asset status and
typed recommendation event contracts, valid and invalid contract fixtures,
contributor-facing example payloads, contract tests, and documentation updates.

### Why it was built that way

Issue #8 is the shared event model epic, so the implementation stayed inside
the existing factory-events package and documentation. The new contracts reuse
the existing `FactoryEvent` envelope and Pydantic validation pattern instead of
adding a new schema system.

### How it works

`validate_event` chooses the payload model from `event_type`, validates the
typed payload, then applies envelope rules such as UTC timestamps, schema
version, simulator metadata, and matching asset identifiers. Asset status
events provide equipment state context, while recommendation events represent
governed, evidence-backed advisory output from Process Sentinel.

### How to run it

```bash
make test-contract
```

### How to test it

```bash
make test-contract
make test
make lint
make typecheck
```

### What to learn next

Use the shared event model as the stable boundary for simulator, ingestion,
Process Sentinel, and API work. Future event additions should include typed
models, fixtures, examples, docs, and contract tests in the same change.

## 2026-05-19 - Manufacturer demo simulator scenario

### What changed

Added the `fill_weight_drift_demo` simulator scenario for the demo-ready
Process Sentinel path. The scenario defines one demo site, area, line, product,
work order, and affected filler asset, then produces baseline operation,
gradual fill-weight drift, and a delayed quality concern.

### Why it was built that way

Issue #120 asks for a polished deterministic demo scenario, so the change stays
inside the existing simulator and Process Sentinel test paths. The scenario
reuses the existing shared event contracts, ingestion flow, and Process
Sentinel drift rule instead of adding separate demo-only logic.

### How it works

The simulator uses the scenario definition to generate deterministic process
and quality JSONL events. Process Sentinel reads the ingested events, detects
the fill-weight drift, attaches process and quality evidence, creates a
human-reviewed recommendation, and leaves enough state for the RCA/CAPA draft
builder to produce a preview.

### How to run it

```bash
make simulate SCENARIO=fill_weight_drift_demo SEED=120 COUNT=30 OUTPUT=.local/events/fill_weight_drift_demo.jsonl
make ingest INPUT=.local/events/fill_weight_drift_demo.jsonl EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl
make sentinel-run EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-unit
make test
make lint
make typecheck
```

### What to learn next

Use this scenario as the stable manufacturer demo input for the upcoming UI,
demo runbook, smoke test, and presentation polish issues.

## 2026-05-19 - Realistic seeded demo data pack

### What changed

Updated the manufacturer demo seed data to use realistic demo names and IDs:
Greenville Demo Site, Packaging Area, Line 2, Filler F-201, Checkweigher
CW-201, OFI Demo Beverage, `WO-DEMO-1007`, and `BATCH-DEMO-1007`. The API demo
domain data now matches those names, and the demo runbook records the expected
IDs and output.

### Why it was built that way

Issue #121 is about making the demo feel like a real manufacturing workflow.
The change keeps the existing event contracts and simulator architecture intact
while improving the seeded data that UI cards, API endpoints, and demo scripts
will display.

### How it works

The simulator emits process and quality events with realistic site, line, work
order, batch, asset, source, trace, and tag fields. The API domain seed exposes
the corresponding display names so overview and detail cards can show readable
manufacturing context without connecting to real plant systems.

### How to run it

```bash
make simulate SCENARIO=fill_weight_drift_demo SEED=120 COUNT=30 OUTPUT=.local/events/fill_weight_drift_demo.jsonl
make ingest INPUT=.local/events/fill_weight_drift_demo.jsonl EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl
make sentinel-run EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-unit
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use these realistic demo IDs as the shared contract for the upcoming demo
runbook, smoke test, and Operations Workbench cards.

## 2026-05-19 - Demo reset and data commands

### What changed

Added `make demo-reset`, `make demo-data`, `make demo-ingest`, and
`make demo-sentinel-run` for the deterministic manufacturer demo path. The demo
runbook, root README, and simulator README now document the commands and their
generated local paths.

### Why it was built that way

Issue #122 needs a reliable pre-call setup flow without touching production
storage or real plant data. Dedicated demo targets keep the polished demo path
repeatable while leaving the generic simulator, ingestion, and Sentinel targets
available for contributor experiments.

### How it works

The demo targets use the seeded `fill_weight_drift_demo` scenario and write all
generated state under `.local/`. `make demo-reset` removes the demo JSONL event
file, local accepted event store, demo dead-letter file, and Sentinel state
directory, then `make demo-data`, `make demo-ingest`, and
`make demo-sentinel-run` rebuild the path from scratch.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
```

### How to test it

```bash
make test-unit
make test
make lint
make typecheck
```

### What to learn next

Build the demo smoke test around these commands so future UI and runbook work
can verify the same reset, seed, ingest, and Sentinel sequence before calls.

## 2026-05-19 - Demo ingestion verification

### What changed

Added demo-specific ingestion tests for the `fill_weight_drift_demo` data path
and documented the expected `make demo-ingest` command, output paths, accepted
count, rejected count, and dead-letter behavior.

### Why it was built that way

Issue #123 is a verification task, not a new connector or storage rewrite. The
implementation keeps the existing ingestion service intact and proves the
manufacturer demo data flows through the same validation and JSONL storage path
as the rest of the MVP.

### How it works

The simulator generates 70 deterministic demo events. Ingestion validates each
event against the shared factory event contracts, writes accepted events to the
demo event store, creates the demo dead-letter file, and reports
accepted/rejected/dead-letter counts in the CLI summary. A mixed-input test also
confirms invalid demo rows are routed to dead-letter storage while valid rows
continue into the accepted store.

### How to run it

```bash
make demo-data
make demo-ingest
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use the verified demo ingestion path as one step in the upcoming full demo smoke
test.

## 2026-05-19 - Demo ingestion troubleshooting notes

### What changed

Added demo ingestion troubleshooting notes to the demo runbook and linked the
demo-specific paths from the ingestion README. The notes list where demo events,
accepted events, dead-letter records, and Sentinel state are written, plus the
expected deterministic counts for a clean demo run.

### Why it was built that way

Issue #124 is about recovering quickly when no detections appear during demo
prep. The docs focus on the smallest reliable recovery path: reset generated
demo state, regenerate deterministic simulator data, ingest it, and rerun
Process Sentinel.

### How it works

The troubleshooting flow keeps all generated files under `.local/`. A clean
demo run should produce 70 generated events, 70 accepted events, 0 rejected
events, 0 dead-letter rows, and one Sentinel detection with evidence and a
recommendation. If those counts drift, the runbook points contributors to the
likely ingestion or path mismatch.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
```

### How to test it

```bash
make docs
make test-integration
make lint
make typecheck
```

### What to learn next

Fold this troubleshooting sequence into the future demo smoke test so failures
can show a clear recovery path before a manufacturer call.

## 2026-05-19 - Demo Sentinel detection verification

### What changed

Added verification for the expected `fill_weight_drift_demo` Process Sentinel
detection and documented the lookup behavior in the demo runbook. The tests now
check the stable detection ID, summary, severity, confidence, related work
order, related asset, and API detail endpoint.

### Why it was built that way

Issue #125 needs confidence that the existing demo data reliably produces the
intended detection. The smallest safe change is to lock down the current
rule-based Sentinel behavior and API exposure instead of adding a new detection
algorithm.

### How it works

The deterministic demo data flows through ingestion into the local event store.
Process Sentinel reads that event store, identifies the gradual fill-weight
drift, writes Sentinel state under `.local/storage/fill_weight_drift_demo_sentinel/`,
and the API exposes the detection through `/sentinel/detections` and
`/sentinel/detections/det_fill_weight_gradual_drift`.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-unit
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this stable detection contract for the upcoming evidence timeline,
recommendation review, RCA/CAPA preview, and full demo smoke test issues.

## 2026-05-19 - Demo detection copy polish

### What changed

Updated the demo Process Sentinel detection summary to use advisory,
manufacturer-friendly language. The tests now verify that the copy explains the
risk without claiming a root cause, and the demo runbook reflects the final
expected wording.

### Why it was built that way

Issue #126 is copy polish for the existing demo detection, not a new detection
algorithm. The summary stays inside the existing deterministic rule output so
the API and planned UI can use the same language without adding another layer.

### How it works

Process Sentinel still detects the fill-weight drift from the same simulator
events. The detection now says the trend may move the affected work order toward
the upper quality limit, framing the output as advisory decision support and
leaving root-cause determination to human investigation.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
```

### How to test it

```bash
make test-unit
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Carry the same advisory wording style into the evidence, recommendation, and
RCA/CAPA preview demo steps.

## 2026-05-19 - Demo evidence timeline readiness

### What changed

Made the demo evidence timeline behavior explicit and test-covered. Evidence is
returned in chronological order, and the tests now verify readable titles,
descriptions, evidence types, source event IDs, scores, and the link between
process signal behavior and the quality concern. The demo runbook includes the
expected evidence endpoint and example evidence items.

### Why it was built that way

Issue #128 asks for demo-ready evidence, not charting or a new investigation
engine. The implementation keeps the existing Process Sentinel evidence model
and API endpoint, adds ordering at the state-store boundary, and locks down the
fields the demo UI will need.

### How it works

Process Sentinel creates process-signal evidence that compares baseline and
recent fill-weight averages, then quality evidence that shows recent quality
checks moving in the same direction. The API returns those records from
`/sentinel/detections/det_fill_weight_gradual_drift/evidence` with timestamps,
titles, descriptions, source event IDs, evidence types, and scores.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-unit
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use the evidence contract in the upcoming recommendation review, RCA/CAPA
preview, and Operations Workbench demo screens.

## 2026-05-19 - Evidence timeline API/UI contract

### What changed

Added an evidence timeline API/UI contract for the Operations Workbench. The
contract documents the endpoint, UI-needed fields, demo response example,
empty-state behavior, error-state behavior, and confirms that the current API
returns the fields needed for the MVP evidence display.

### Why it was built that way

Issue #129 is a contract alignment task between API and UI work. The backend
already returns the required evidence fields, so the smallest useful change is a
stable contract document plus tests for the documented empty and not-found
states.

### How it works

The Workbench should call
`GET /sentinel/detections/{detection_id}/evidence` and render the returned
chronological evidence items. Each item includes the evidence type, timestamp,
title, description, source event IDs, and score. Existing detections with no
evidence return an empty array; missing detections return the standard
`detection_not_found` error shape.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this contract when implementing the Operations Workbench evidence timeline
component.

## 2026-05-19 - Recommendation review workflow

### What changed

Verified the demo recommendation review workflow and tightened the API response
used by the future Operations Workbench confirmation state. The recommendation
endpoints now have tests for the demo recommendation fields and approve, reject,
and defer decision paths.

### Why it was built that way

Issue #130 is about proving the governed review path for the demo, not adding
multi-user approval chains or production electronic signatures. The existing
local Sentinel state store already supports decisions, so the change keeps the
workflow simulator-backed and human-reviewed.

### How it works

Process Sentinel creates a `needs_review` recommendation with a recommended
action, rationale, risk level, approval requirement, and evidence IDs. A reviewer
posts to `/approve`, `/reject`, or `/defer` with their name and reason. The API
updates local recommendation state, records a local approval decision and audit
event, and returns confirmation fields including reviewer, decision, reason,
timestamp, and recommendation ID.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use the documented review response shape when building the Workbench
recommendation approval panel.

## 2026-05-19 - RCA/CAPA draft preview contract

### What changed

Verified the demo RCA/CAPA draft generation path and added an explicit
`human_review_required` field to the draft response. The API and Sentinel tests
now check the draft title, problem statement, evidence summary, recommended
containment, CAPA placeholder structure, and human-review requirement.

### Why it was built that way

Issue #131 only needs a previewable quality-facing draft for the manufacturer
demo. The implementation keeps the draft derived from existing detection,
evidence, and governed recommendation state rather than adding a Markdown export
pipeline, QMS integration, or automatic CAPA creation.

### How it works

The API calls the local Sentinel state store for
`GET /reports/rca-capa-drafts/{detection_id}`. The store looks up the detection,
collects its evidence descriptions, finds the matching recommendation action,
and returns draft data marked as requiring human review.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

### How to test it

```bash
make test-unit
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this response shape when building the Workbench RCA/CAPA draft preview.

## 2026-05-19 - Backend demo API smoke test

### What changed

Added a backend-only smoke test for the deterministic demo data path. The new
`make demo-api-smoke` command verifies the generated demo event store and checks
the API app for the expected detection, evidence, recommendation, decision, and
RCA/CAPA draft responses.

### Why it was built that way

Issue #136 needs demo readiness coverage without waiting for browser E2E. The
smoke test runs against a temporary copy of local demo state so it can exercise
the decision endpoint without changing the prepared demo files.

### How it works

After `make demo-data`, `make demo-ingest`, and `make demo-sentinel-run`, the
smoke command creates a FastAPI test client for the local demo event store and a
copied Sentinel state directory. It fails with a clear setup message when the
demo files are missing.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make demo-api-smoke
```

### How to test it

```bash
make test-integration
make test
make lint
make typecheck
```

### What to learn next

Use this backend smoke test as the stable base for the later browser E2E demo
workflow.

## 2026-05-19 - Operations Workbench app shell

### What changed

Created the first runnable Next.js Operations Workbench shell under `apps/web`.
The app includes a shared header, primary navigation, Overview, Detections,
Recommendations, and RCA/CAPA Draft placeholder routes, plus a configurable API
base URL.

### Why it was built that way

Issue #95 is the frontend foundation for the demo, not the full Workbench
workflow. The shell keeps UI scope small, labels simulator-backed demo data
clearly, and avoids auth, deployment, enterprise navigation, or production
tenant concepts.

### How it works

The app uses Next.js App Router routes under `apps/web/app`. The API target is
read from `NEXT_PUBLIC_API_BASE_URL` and defaults to `http://127.0.0.1:8000`.
Placeholder pages document which backend endpoints later issues should connect
to.

### How to run it

```bash
cd apps/web
npm install
npm run dev
```

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Connect the detection placeholder to the FastAPI detection and evidence
endpoints.

## 2026-05-19 - Workbench API client

### What changed

Added a typed Workbench API client under `apps/web/lib/api-client.ts` for the
local FastAPI demo endpoints. The Overview, Detections, Recommendations, and
RCA/CAPA Draft pages now use that client, show loading states, and render simple
API connection errors when the backend is unavailable.

### Why it was built that way

Issue #100 needs a small hand-written client, not a generated OpenAPI client or
production gateway layer. The implementation keeps the demo UI simulator-backed,
readable, and human-review oriented while leaving full recommendation action UI
for later Workbench issues.

### How it works

The client reads `NEXT_PUBLIC_API_BASE_URL`, defaults to
`http://127.0.0.1:8000`, and calls the existing detection, evidence,
recommendation, decision, health, and RCA/CAPA draft endpoints with typed
response shapes. Pages catch client errors and display a user-readable message
instead of crashing the demo view.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Turn the read-only recommendation preview into a governed review panel that can
approve, reject, or defer recommendations with reviewer and reason fields.

## 2026-05-19 - Factory overview dashboard

### What changed

Updated the Operations Workbench overview page into the first manufacturer-facing
demo dashboard. The page now shows simulator-backed site context, current line,
asset, work order, product, active detection count, pending recommendation count,
the most important detection summary, and an `Open detection` CTA.

### Why it was built that way

Issue #114 is the first demo screen, not a production KPI dashboard. The
implementation stays read-only, uses existing local FastAPI endpoints, and avoids
real-time updates, multi-site behavior, and advanced charts.

### How it works

The page loads health, site, area, equipment, batch, detection, and recommendation
data through the Workbench API client. It filters active detections and pending
recommendations, selects the most important detection by severity and confidence,
and uses existing demo-domain data for the visible factory context.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Turn the Detections route into a focused detection list and detail workflow that
preserves the same simulator-backed demo framing.

## 2026-05-19 - Detection list page

### What changed

Updated the Operations Workbench Detections route to list every Process Sentinel
detection returned by the local demo API. Each detection shows summary, severity,
confidence, status, time window, related work order, related assets, and an
`Open detection` link. Added a read-only detection detail route for click-through
from the list.

### Why it was built that way

Issue #96 is the detection list and click-through slice. The implementation
keeps scope to API-backed detection data and avoids filtering, pagination,
search, editable fields, and evidence timeline work that belong to later issues.

### How it works

The list page calls `GET /sentinel/detections` through the Workbench API client.
Each card links to `/detections/{detection_id}`, where the detail route calls
`GET /sentinel/detections/{detection_id}` and renders the same read-only
detection context.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Add the evidence timeline to the detection detail workflow without making
detections editable.

## 2026-05-20 - Detection detail page

### What changed

Expanded the Operations Workbench detection detail route into a manufacturer
demo screen. It now shows the explicit detection type, severity, confidence,
status, time window, related work order, related assets, a plain-English `Why
this was flagged` explanation, and links or sections for Evidence timeline,
Recommendation review, and RCA/CAPA draft follow-up.

### Why it was built that way

Issue #97 is still read-only detail context. The page uses the existing
simulator-backed detection endpoint and avoids editable fields, closing
detections, advanced analytics, or production investigation workflow.

### How it works

The route reads the detection ID from `/detections/{detection_id}`, calls
`GET /sentinel/detections/{detection_id}` through the Workbench API client, and
formats the returned detection fields for the UI. Missing detections render a
specific readable state instead of being treated like a generic API outage.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

Then open `/detections`, choose a detection, and verify the detail screen.

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Replace the Evidence timeline section placeholder with API-backed timeline
items while preserving the same human-reviewed advisory boundary.

## 2026-05-20 - Evidence timeline component

### What changed

Added the API-backed evidence timeline to the Operations Workbench detection
detail page. The timeline loads evidence for the selected detection, sorts it
chronologically, labels evidence as simulator-backed demo data, shows evidence
type, timestamp, title, description, score/relevance, source event IDs, and a
plain-English `What this means` section.

### Why it was built that way

Issue #98 is about making the evidence behind a detection understandable, not
adding charts or source-event drilldown. The implementation stays inside the
existing detection detail workflow and uses the already documented evidence API
contract.

### How it works

The detail route calls both `GET /sentinel/detections/{detection_id}` and
`GET /sentinel/detections/{detection_id}/evidence` through the Workbench API
client. Evidence is sorted by timestamp before rendering. Each evidence type
gets a visually distinct badge, and empty evidence arrays render a readable
empty state instead of an error.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

Open `/detections`, choose a detection, and review the Evidence timeline
section on the detail page.

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Connect the governed recommendation review page to the selected detection while
keeping approve, reject, and defer actions human-controlled and audited.

## 2026-05-20 - Recommendation review panel

### What changed

Built the governed recommendation review panel for the Operations Workbench.
The recommendation page can load the recommendation linked to the selected
detection, show the recommended action, rationale, risk level, approval
requirement, status, linked evidence IDs, reviewer and reason fields, and
approve, reject, or defer controls. After a decision is recorded, the page shows
the returned decision result and refreshed recommendation status.

### Why it was built that way

Issue #99 demonstrates the human approval loop without adding multi-user
workflow, electronic signatures, production validation claims, or an audit-log
browser. The UI clearly frames recommendations as advisory and human-reviewed,
and it calls only the existing simulator-backed review API.

### How it works

Detection detail links to `/recommendations?detection_id={detection_id}`. The
recommendation page loads recommendations from `GET /recommendations`, selects
the one linked to the current detection, and passes it into a small client-side
review panel. The panel posts to approve, reject, or defer endpoints with the
reviewer and reason, then reloads the recommendation to show the updated status.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

Open `/detections`, choose a detection, follow `Recommendation review`, enter a
reviewer and reason, and submit approve, reject, or defer.

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Connect the RCA/CAPA draft preview to the selected detection and keep the draft
clearly marked as human-reviewed advisory content.

## 2026-05-20 - Recommendation decision audit feedback

### What changed

Made the Workbench post-decision feedback explicit for governed recommendation
reviews. After approve, reject, or defer, the panel now shows the reviewer,
decision, reason, timestamp, recommendation ID, and refreshed recommendation
status without a page refresh. The copy labels this as demo audit feedback, not
a validated production audit record or electronic signature. The local API now
allows configured Workbench origins so browser-side decision POST requests can
reach the simulator-backed API during local demos.

### Why it was built that way

Issue #115 asks for visible governance feedback without expanding into a full
audit log browser or compliance validation package. The current API returns the
decision from the POST response, so the UI uses that response for the demo while
documenting the missing audit-read endpoint as follow-up issue #159.

### How it works

The recommendation review panel posts the reviewer and reason to the selected
approve, reject, or defer endpoint. The returned decision response populates the
demo audit feedback block immediately, and the panel reloads the recommendation
detail so the displayed status matches backend state. FastAPI CORS middleware
allows the configured local Workbench origins to make those browser-side POST
requests.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

Open `/recommendations`, enter a reviewer and reason, and submit approve,
reject, or defer to see the demo audit feedback.

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Add a backend read endpoint for recommendation decision/audit history so the
Workbench can reload demo audit feedback from persisted state.

## 2026-05-20 - RCA/CAPA draft preview page

### What changed

Built the RCA/CAPA draft preview page for the Operations Workbench. The page now
loads the draft for the selected `detection_id`, shows the title, problem
statement, evidence summary, recommended containment, CAPA placeholder, human
review status, and includes a copy button for plain-text draft review.

### Why it was built that way

Issue #116 only needs a demo-ready preview of the existing draft endpoint, not a
formal export pipeline or QMS integration. The UI uses the existing
`GET /reports/rca-capa-drafts/{detection_id}` endpoint and keeps the draft
clearly labeled as simulator-backed, human-reviewed decision support.

### How it works

Detection detail and recommendation review link to
`/rca-capa-draft?detection_id={detection_id}`. The draft page reads the query
parameter, requests the draft from the API, and renders separate review sections
for the problem statement, evidence, containment, and CAPA placeholder. Missing
drafts show a readable error state.

### How to run it

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In a second terminal:

```bash
cd apps/web
npm run dev
```

Open `/detections`, choose a detection, and follow the RCA/CAPA draft link.

### How to test it

```bash
cd apps/web
npm run lint
npm run typecheck
npm test
npm run build
```

### What to learn next

Add the Workbench smoke test that walks the full manufacturer demo path through
detection, evidence, recommendation review, decision feedback, and RCA/CAPA
preview.

## 2026-05-20 - One-command demo runner

### What changed

Added `make demo` for the deterministic manufacturer demo path. The target
resets generated demo state, generates demo data, ingests it, runs Process
Sentinel, runs the backend demo smoke test, and prints the API and Operations
Workbench startup commands with expected demo URLs.

### Why it was built that way

Issue #134 asks for repeatable demo orchestration without introducing a
production process supervisor or deployment stack. The target reuses the
existing demo Make targets and keeps long-running API and frontend servers as
explicit follow-up commands so the output is safe and predictable.

### How it works

`make demo` chains `demo-reset`, `demo-data`, `demo-ingest`,
`demo-sentinel-run`, and `demo-api-smoke`. After the smoke test passes, it
prints the expected detection ID `det_fill_weight_gradual_drift`, the expected
recommendation ID `rec_fill_weight_gradual_drift`, the API startup command, the
Workbench startup command, and the main API/UI URLs to open during the demo.

### How to run it

```bash
make demo
```

Then start the API and Workbench with the commands printed by the target.

### How to test it

```bash
make test
make demo
```

### What to learn next

Add the browser-level Workbench smoke test so `make demo` can prepare state and
the frontend test can verify the full visible demo workflow.

## 2026-05-20 - Manufacturer demo runbook

### What changed

Added `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md` for the 8-10 minute
manufacturer demo. The runbook includes prerequisites, exact setup commands,
expected outputs, expected API and Workbench URLs, troubleshooting, talk track,
demo boundaries, and post-demo feedback prompts.

### Why it was built that way

Issue #117 asks for a founder/contributor-facing pre-call checklist and script,
not a new runtime feature. The new runbook builds on the existing technical demo
runbook and keeps all claims simulator-backed, advisory, and human-reviewed.

### How it works

The runbook starts with `make demo`, which prepares deterministic demo state and
verifies the backend path. It then starts the API and Workbench with the demo
event store and Sentinel state so the presenter can show detection, evidence,
recommendation review, decision feedback, and RCA/CAPA draft preview.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
make test
make demo
```

### What to learn next

Use a live manufacturer conversation to refine the talk track, especially which
evidence, approvals, and validation-aware handoffs matter most for a first site
pilot.

## 2026-05-20 - Demo troubleshooting guide

### What changed

Added `docs/demo/TROUBLESHOOTING.md` for local manufacturer demo failure
recovery. The guide covers missing dependencies, no detections, API not running,
Workbench API connection issues, stale local state, empty RCA/CAPA drafts, and
recommendation decision feedback.

### Why it was built that way

Issue #135 asks to reduce demo failure risk without creating a production
incident runbook. The guide stays focused on simulator-backed demo recovery and
keeps production concerns, real plant connectors, cloud deployment, and
validated audit expectations out of scope.

### How it works

The guide starts with the known-good `make demo` reset path, then gives
symptoms, likely causes, intentional reproduction steps, and recovery commands
for each demo failure mode. It links from the technical demo runbook, the
manufacturer demo runbook, the root README, and the Workbench README.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/pytest services/simulator/tests/test_demo_troubleshooting_docs.py
make demo
```

### What to learn next

Turn the manual troubleshooting cases into an automated demo smoke test that can
exercise API-down, stale-state, and no-detection paths without requiring a live
browser.

## 2026-05-20 - Operations Workbench Playwright smoke test

### What changed

Added a local Playwright smoke test for the simulator-backed Operations
Workbench demo path. The test opens the overview, navigates to detections and
detection detail, inspects the evidence timeline, records approve/reject/defer
recommendation decisions, and previews the RCA/CAPA draft.

### Why it was built that way

Issue #101 asks for a reliable browser smoke test without broad production CI
hardening. The test uses the existing `make demo`, FastAPI API, and Next.js app
commands so it exercises the same local path used during manufacturer demo
preparation.

### How it works

Playwright starts the API against the deterministic demo event store and
Sentinel state, starts the Workbench with `NEXT_PUBLIC_API_BASE_URL` pointed at
the local API, and resets demo state with `make demo` before each decision path.
If demo-state preparation fails, the test surfaces the captured `make demo`
output to make the missing step clear.

### How to run it

```bash
cd apps/web
npx playwright install chromium
npm run test:e2e
```

From the repository root:

```bash
make test-e2e
```

### How to test it

```bash
make test-e2e
make test
cd apps/web
npm test
npm run lint
npm run typecheck
npm run build
```

### What to learn next

Move the Playwright smoke test into GitHub Actions under follow-up issue #165
after the local browser path stays stable and CI runtime constraints are
understood.

## 2026-05-20 - Pre-demo checklist

### What changed

Added `docs/demo/PRE_DEMO_CHECKLIST.md` and linked it from the manufacturer demo
runbook. The checklist covers clean repo status, dependencies, deterministic
demo setup, API and Workbench startup, smoke-test evidence, expected detection,
recommendation review, RCA/CAPA draft visibility, and talk-track review.

### Why it was built that way

Issue #137 asks for a final call-prep checklist, not a new production readiness
or security process. Keeping it under `docs/demo/` makes it easy to scan before
a manufacturer call while preserving the simulator-backed MVP boundary.

### How it works

The checklist follows the demo path in order: confirm environment readiness,
generate deterministic demo state with `make demo`, start the API and Workbench,
verify the expected detection and governed recommendation, test a
human-reviewed decision, and confirm the RCA/CAPA draft preview. It also repeats
the simulator-backed and human-review caveats that should be stated during the
opening script.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/pytest services/simulator/tests/test_pre_demo_checklist_docs.py
make docs
```

### What to learn next

Use the checklist during the next local demo rehearsal and tighten any item that
is too vague to complete quickly before a live manufacturer call.

## 2026-05-20 - Manufacturer demo UI polish

### What changed

Added shared Workbench status badges and applied them to detection severity,
detection status, recommendation status, recommendation risk, API health, and
RCA/CAPA draft metadata. The Workbench also has a laptop-width layout adjustment
so metric panels stay readable during the manufacturer demo.

### Why it was built that way

Issue #133 asks for basic demo polish without a full design system. A small
shared badge primitive keeps severity and status values scannable across the
existing pages without changing backend contracts or introducing new UI
architecture.

### How it works

Workbench pages still read actual API state from the local FastAPI demo backend.
The UI formats enum values as readable badges and uses simple tone mappings for
severity, status, and risk so the demo remains understandable on a laptop
screen. No raw JSON panels were added.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
npm run build
```

### What to learn next

Run through the laptop demo path with a reviewer and note any label, spacing, or
badge wording that slows down the 8-10 minute talk track.

## 2026-05-20 - README demo workflow

### What changed

Added a `Run the Demo` section to `README.md` with the deterministic demo
commands, expected smoke-test output, expected detection and recommendation IDs,
Workbench startup path, runbook links, proof points, and post-demo boundaries.
The README now describes `apps/web` and `make test-e2e` as active demo paths
instead of placeholders.

### Why it was built that way

Issue #138 asks the repository README to communicate the demo path clearly
without rewriting the whole README or adding production deployment docs. The new
section keeps the first MVP direction centered on the simulator-backed Process
Sentinel workflow.

### How it works

The README points contributors to `make demo` for deterministic local state,
then to the API and Workbench commands used by the manufacturer demo. It states
what the demo proves and separates post-demo work such as production readiness,
validated GxP use, real plant integration, authentication/RBAC, and closed-loop
writeback.

### How to run it

```bash
make demo
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
cd apps/web
npm run dev
```

### How to test it

```bash
.venv/bin/python -m pytest services/simulator/tests/test_readme_demo_workflow_docs.py
make demo
```

### What to learn next

Have a new contributor follow only the README demo section and note any missing
setup context before the next manufacturer-facing handoff.

## 2026-05-20 - Process Sentinel epic closure

### What changed

Tightened Process Sentinel tests so they explicitly cover the issue #11 epic
criteria for normal, gradual drift, and sudden excursion scenarios. Added
documentation for MVP detection assumptions, queryable outputs, evidence
references, advisory recommendations, and current limitations.

### Why it was built that way

The drift workflow already existed, so the smallest useful change was to make
the epic acceptance criteria explicit and durable instead of adding new rule
architecture. The implementation remains rule-based, simulator-backed, and
human-reviewed.

### How it works

Process Sentinel reads accepted factory events, applies deterministic rules for
fill-weight drift and nozzle-pressure excursion, writes detections, evidence,
and recommendations to local JSON state, and exposes that state through the
API. Evidence items carry `source_event_ids` so findings can be traced back to
simulator events.

### How to run it

```bash
make simulate SCENARIO=gradual_drift
make ingest INPUT=.local/events/gradual_drift.jsonl
make sentinel-run
make api
```

### How to test it

```bash
.venv/bin/python -m pytest services/process-sentinel/tests
make test
```

### What to learn next

Use the current deterministic rules as the baseline before adding any new
process or quality drift modes, and require each new rule to document its
threshold assumptions and evidence references.

## 2026-05-22 - Workbench demo API connection notice

### What changed

Added a reusable Workbench demo notice and a local API connection banner for
issue #176. The Overview page now shows the configured FastAPI target, health
state, and simulator-backed API source, and API failures show presenter-friendly
recovery steps instead of a terse fetch error.

### Why it was built that way

The issue is a demo-readiness UI task, so the change stays in the existing
Workbench shell, demo-state components, tests, and runbook. It does not add
production observability, retry infrastructure, an environment switcher, or any
new backend behavior.

### How data flows through it

The Overview page still calls `GET /health` through the existing typed API
client. A successful response feeds the API connection banner. A failed request
is converted into safe recovery copy that shows the configured
`NEXT_PUBLIC_API_BASE_URL` target and tells the presenter how to restart the
local simulator-backed demo.

### How to run it

```bash
make demo
make api
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
```

### What to learn next

Practice the demo with the API intentionally stopped once, then confirm the
presenter can recover using only the visible target and recovery guidance.

## 2026-05-22 - Workbench empty and error state audit

### What changed

Tightened the Operations Workbench loading, empty, missing-data, and API-error
states for issue #177. Empty and missing demo-data panels now use status
semantics and short `Next step:` recovery copy, while API connection failures
remain alert panels with local API guidance.

### Why it was built that way

The Workbench already had the required routes and most state panels, so the
smallest useful change was to refine existing components and route copy instead
of adding a global error boundary or production monitoring feature. Missing demo
data is separated from API connectivity to keep local rehearsal issues from
looking like product failures.

### How data flows through it

Each route still calls the existing local FastAPI endpoints. Empty arrays and
404-style missing IDs render local demo recovery panels. Network/API failures
flow through `ApiErrorPanel`, preserving `role="alert"` and the configured API
target guidance.

### How to run it

```bash
make demo
make api
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
make test-e2e
```

### What to learn next

During rehearsal, intentionally visit a stale detection URL and confirm the
presenter can recover from the visible `Next step:` text without opening docs.

## 2026-05-22 - Workbench accessibility baseline

### What changed

Added a focused accessibility baseline for issue #179. The Workbench now has a
skip link, a named main content target, stronger visible focus styling, form
helper/status text for governed recommendation decisions, and clearer semantic
ordering for the evidence timeline.

### Why it was built that way

The issue asks for a practical demo baseline, not a full design system or WCAG
certification effort. The change stays in the existing Workbench shell,
components, styles, smoke test, and runbook so the manufacturer demo remains
small, keyboard navigable, and understandable.

### How data flows through it

The data flow is unchanged. Process Sentinel detections, evidence,
recommendations, and RCA/CAPA draft data still come from the local FastAPI demo
API. The accessibility changes improve how existing states and controls are
announced and reached.

### How to run it

```bash
make demo
make api
cd apps/web
npm run dev
```

### How to test it

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
make test-e2e
```

### What to learn next

Before the external demo, walk the route flow with only the keyboard and record
any remaining non-blocking accessibility debt in the runbook.

## 2026-05-27 - Runtime wording alignment

### What changed

Updated issue #240 runtime wording across the API and Workbench. The API health
response now reports `source_mode`, `storage_backend`, and `connector_mode`, and
the Workbench status, recovery, empty, evidence, recommendation, and RCA/CAPA
draft copy now points to Demo-Factory, the FIP Docker Compose stack, and local
API health checks.

### Why it was built that way

The runtime now treats Demo-Factory and local protocol services as external
sources. The smallest useful change was to keep the existing endpoints and page
structure while replacing source/recovery language and adding tests that guard
against the old default wording returning.

### How data flows through it

Demo-Factory or local protocol sources feed read-only connector ingestion.
FactoryEvents are stored in the configured backend, Process Sentinel creates
detections, evidence, recommendations, and draft investigation text, and the
Workbench reads that state through the FIP API. No Workbench action performs
industrial writeback, product disposition, QMS/MES updates, or production CAPA
creation.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
curl http://localhost:8000/health
```

### How to test it

```bash
cd apps/web && npm test
make test
make lint
make typecheck
```

### What to learn next

Run the full Compose smoke path from issue #241 and confirm the visible
Workbench recovery copy matches the real failure modes for Demo-Factory,
connector ingestion, Process Sentinel, API, and web startup.

## 2026-05-27 - Compose smoke test

### What changed

Added the issue #241 Compose smoke path. `make compose-smoke` now starts or
verifies the FIP Docker Compose stack, checks expected services, validates API
runtime metadata, confirms connector-ingested FactoryEvents, verifies readable
Process Sentinel state, and confirms the Workbench renders. The smoke command
uses FIP host ports `18000` and `13000` so it can run beside the full
Demo-Factory stack.

### Why it was built that way

The smoke path is a small Python helper under the existing API service package
so it can reuse the repo-local Python environment and Makefile conventions
without adding dependencies. It assumes Demo-Factory is already running as the
external local source fixture and keeps all checks read-only.

### How data flows through it

Demo-Factory protocol sources are consumed by the FIP read-only connector
worker through checked-in connection fixtures. Events are written to the
configured Postgres event store, Process Sentinel reads those events and writes
state, the API exposes health/events/detections, and the smoke helper verifies
the Workbench can render against the composed API.

### How to run it

```bash
cd ../Demo-Factory
docker compose up -d --build
cd ../Factory-Intelligence-Platform
make compose-smoke
```

### How to test it

```bash
.venv/bin/python -m pytest services/api/tests/test_compose_smoke.py
make test
make lint
make typecheck
```

### What to learn next

Run the smoke path with Demo-Factory intentionally stopped once and compare the
failure output against the runtime troubleshooting guide. Tighten any recovery
copy that does not lead directly to the missing source, service, or log output.

## 2026-05-27 - Production operations console copy

### What changed

Updated the operator console copy and information hierarchy so Overview,
Detections, Recommendations, RCA/CAPA Draft, and shared status panels read as a
validation operations workspace instead of a simulator/demo screen. Added shared
product copy constants for site, environment, data source, and writeback policy
labels.

### Why it was built that way

The UI still runs against the same local/API-backed data and remains read-only,
but simulator and endpoint details are lower-priority diagnostics instead of
primary operator-facing content. Recommendation and draft screens still state
that human review is required before external execution or quality submission.

### How data flows through it

The Workbench continues to load site context, detections, evidence,
recommendations, and RCA/CAPA drafts through the FIP API. The frontend only
changes labels, grouping of status information, and empty/error copy; no
writeback or external submission path was added.

### How to run or test it

```bash
cd apps/web && npm test
cd apps/web && npm run build
cd apps/web && npm run lint
cd apps/web && npm run typecheck
make test
make lint
make typecheck
PLAYWRIGHT_API_PORT=8001 PLAYWRIGHT_WEB_PORT=3001 PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npm run test:e2e
```

### What to learn next

Review the operator screens with a narrower viewport and verify that diagnostic
endpoint details remain available where useful without competing with the case,
evidence, recommendation, and quality-documentation workflow.

## 2026-05-27 - Reference-style operations shell

### What changed

Reworked the web shell and Process Sentinel page to follow the provided
operations-console reference: dark left navigation, top operations toolbar,
sidebar data-freshness panel, compact page chrome, workflow stage strip,
detection queue, selected finding detail, evidence timeline, and governed
recommendation panel. Added persistent "Configure Connections" links in the
top bar, sidebar, and Process Sentinel action area.

### Why it was built that way

The reference emphasizes a dense master-detail workflow rather than separate
card-heavy demo screens. The implementation keeps the existing API contracts and
read-only behavior while making connection configuration discoverable through
the existing Connections route.

### How data flows through it

Process Sentinel now loads detections, recommendations, equipment, and selected
evidence from the FIP API, then renders the highest-priority case as the
selected finding. Configuration actions route to the existing read-only
connection profile workspace; they do not start ingestion or perform industrial
writeback.

### How to run or test it

```bash
cd apps/web && npm test
cd apps/web && npm run build
cd apps/web && npm run lint
cd apps/web && npm run typecheck
make test
make lint
make typecheck
PLAYWRIGHT_API_PORT=8001 PLAYWRIGHT_WEB_PORT=3001 PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npm run test:e2e
```

### What to learn next

Review the live UI against the reference image at desktop and narrow widths,
then decide whether Detections should remain as a separate list page or become a
secondary route that reuses the same master-detail Process Sentinel shell.

## 2026-05-27 - Sidebar bottom panel removed

### What changed

Removed the bottom-left sidebar data-freshness panel and its sidebar
"Configure Connections" button. Connection configuration remains available from
the top operations toolbar and the Process Sentinel workbench actions.

### Why it was built that way

The reference-style shell should keep the primary navigation quiet and avoid
extra bottom-left status content when it distracts from the workbench.

### How data flows through it

No data flow changed. The existing Connections route still handles connection
profile setup and diagnostics; this change only removes duplicate sidebar
chrome.

### How to run or test it

```bash
cd apps/web && npm test
cd apps/web && npm run build
cd apps/web && npm run lint
cd apps/web && npm run typecheck
PLAYWRIGHT_API_PORT=8001 PLAYWRIGHT_WEB_PORT=3001 PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npm run test:e2e
```

### What to learn next

Check whether the top toolbar connection action is enough, or whether the
Connections nav item should be visually emphasized instead.

## 2026-05-27 - Dashboard overview redesign

### What changed

Replaced the oversized Overview hero and large metric cards with a compact
operations dashboard. The new layout includes a command header, single context
question input, compact KPI row, priority case panel, operational context,
integration/governance summary, and an Obsidian-style factory context graph.

### Why it was built that way

The previous Overview repeated the same prompt label and made secondary status
values visually larger than the actual work. The new design makes factory
relationships visible first while keeping case review and connection
configuration one click away.

### How data flows through it

The Overview still reads the same FIP API data, with one added read of process
signals so the graph can show the asset-to-signal relationship. The graph is a
read-only visualization; it does not change mappings, connections, or
recommendations.

### How to run or test it

```bash
cd apps/web && npm test
cd apps/web && npm run build
cd apps/web && npm run lint
cd apps/web && npm run typecheck
PLAYWRIGHT_API_PORT=8001 PLAYWRIGHT_WEB_PORT=3001 PLAYWRIGHT_BASE_URL=http://127.0.0.1:3001 npm run test:e2e
```

### What to learn next

Replace the static graph positioning with a small reusable graph layout helper
once more assets, connections, and mappings are available on the Overview.
