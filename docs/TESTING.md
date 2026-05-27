# Testing Strategy

## Purpose

Testing is a core part of the Factory Intelligence Platform. Codex should not add features without tests.

## Test Pyramid

```text
Many unit tests
Some integration tests
Some contract tests
Fewer end-to-end tests
```

## Test Categories

### Unit Tests

Use unit tests for:

- Drift detection rules
- Event validation
- Recommendation logic
- Evidence scoring
- Report generation
- Utility functions

### Integration Tests

Use integration tests for:

- Ingestion → validation → storage
- API → database
- Detection service → event store
- Recommendation service → approval service

### Contract Tests

Use contract tests for:

- Factory event schemas
- API request/response models
- Event topic naming
- Backward compatibility

### End-to-End Tests

Use Playwright for user workflows:

1. Start local stack.
2. Generate drift scenario.
3. Open web UI.
4. See detection.
5. Open evidence timeline.
6. Review recommendation.
7. Approve/reject recommendation.
8. View RCA/CAPA draft.
9. Confirm audit state.

## MVP Test Commands

Current commands:

```bash
make test
make test-unit
make test-integration
make test-contract
make test-e2e
make demo-api-smoke
make compose-smoke
make lint
make typecheck
```

`make test-e2e` runs the local Operations Workbench Playwright smoke test. The
current test still exercises the direct local API and Workbench path. Use
`make compose-smoke` for the Dockerized Demo-Factory plus FIP runtime path.

The Playwright smoke test is local-only for now. CI integration is intentionally
tracked separately in #165 so this issue can keep the first browser workflow
reliable before hardening it for GitHub Actions.

`make demo-api-smoke` is a legacy backend-only smoke test for generated local
state. It is retained for compatibility. Prefer the Docker/Demo-Factory runtime
path for new documentation and issue work.

`make compose-smoke` starts or verifies the FIP Compose stack after
Demo-Factory is already running separately. It checks expected services, API
runtime metadata, connector-ingested FactoryEvents, readable Process Sentinel
state, and Workbench rendering.

The smoke target uses `http://localhost:18000` for the FIP API and
`http://localhost:13000` for the FIP Workbench so it can run alongside the full
Demo-Factory stack, which may use ports `8000` and `3000`.

## Docker Compose Runtime Checks

Detailed runtime commands live in `docs/runtime/DOCKER_COMPOSE.md`, with
troubleshooting in `docs/runtime/TROUBLESHOOTING.md`.

Validate the FIP Compose file without starting containers:

```bash
docker compose -f infra/docker/docker-compose.yml config
```

Start Demo-Factory before FIP when validating the local runtime:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Start, inspect, and stop FIP:

```bash
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
docker compose -f infra/docker/docker-compose.yml down
```

Run the composed smoke path before opening Docker runtime PRs:

```bash
make compose-smoke
```

If no FactoryEvents are visible through the API, the smoke command exits
non-zero with missing-source recovery guidance and Compose log snippets.

Use `docker compose down` for normal shutdown. Use
`docker compose -f infra/docker/docker-compose.yml down -v` only when a test or
manual reset intentionally deletes FIP named volumes.

Postgres runtime integration tests are guarded so regular local and CI runs do
not mutate a developer database accidentally. To run them, provide an isolated
test database URL:

```bash
FACTORY_TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/factory_intelligence .venv/bin/python -m pytest services/ingestion/tests/test_postgres_event_store.py services/process-sentinel/tests/test_postgres_state_store.py services/api/tests/test_postgres_runtime_api.py
```

## Backend Testing

Current tools:

- `pytest`
- `httpx`
- `ruff`
- `compileall` for the initial syntax/type-import gate

Current expectations:

```bash
make test
make lint
make typecheck
```

## Frontend Testing

Recommended tools:

- `vitest`
- `@testing-library/react`
- `playwright`
- `eslint`
- `tsc --noEmit`

Example expectations:

```bash
cd apps/web
npm test
npm run lint
npm run typecheck
npx playwright test
```

Before the first Playwright run on a new machine, install the browser runtime:

```bash
cd apps/web
npx playwright install chromium
```

Then run either:

```bash
make test-e2e
```

or:

```bash
cd apps/web
npm run test:e2e
```

If local state cannot be prepared, the smoke test fails with captured setup
output so the missing ingestion, Sentinel, or API step is visible in the
failure log.

## External Source And Legacy Fixture Testing

Demo-Factory protocol fixtures and any retained legacy generated-data fixtures
must be deterministic for tests.

Requirements:

- Seeded random generation
- Scenario fixtures
- Known expected drift windows
- Known expected quality outcomes
- Fast local execution

## Drift Detection Tests

Every drift rule should test:

- Normal case
- Drift case
- Missing data
- Noisy data
- Boundary condition
- False positive prevention

## Contract Test Fixtures

Maintain fixtures under:

```text
packages/test-fixtures/
```

Suggested fixture groups:

```text
valid-events/
invalid-events/
drift-scenarios/
api-responses/
```

## CI Expectations

The initial CI can be simple:

- Validate docs links or markdown formatting if configured
- Run backend tests if backend exists
- Run frontend tests if frontend exists
- Run e2e tests once app stack exists

Do not block early documentation work on missing app code. CI can evolve with the repo.
