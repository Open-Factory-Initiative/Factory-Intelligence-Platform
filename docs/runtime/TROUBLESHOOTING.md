# Runtime Troubleshooting

Use this guide for the local Docker Compose runtime documented in
`docs/runtime/DOCKER_COMPOSE.md`.

## Docker Daemon Is Not Running

Symptoms:

- `Cannot connect to the Docker daemon`
- `docker compose` exits before reading the Compose file
- Docker Desktop is not started

Checks:

```bash
docker version
docker compose -f infra/docker/docker-compose.yml config
```

Fix:

Start Docker Desktop or your compatible Docker runtime, then rerun:

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

## Demo-Factory Is Not Running

FIP should consume protocol data from the separate Demo-Factory source stack.
Start it before FIP:

```bash
cd ../Demo-Factory
docker compose up -d --build
docker compose ps
docker compose logs -f
```

Demo-Factory is a local development source fixture, not production validation
evidence.

## Port Conflict

Symptoms:

- Docker reports a port is already allocated.
- API, Workbench, Postgres, or protocol fixture ports fail to bind.

Expected local ports include:

- API: `8000`
- Workbench: `3000`
- Postgres: `5432`
- Demo-Factory protocol services: owned by the Demo-Factory checkout

Checks:

```bash
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
```

Fix:

Stop the conflicting local process or adjust the development port in the
service configuration. Use `docker compose down` for normal FIP shutdown:

```bash
docker compose -f infra/docker/docker-compose.yml down
```

Do not use `docker compose down -v` for a port conflict unless you also intend
to delete FIP named volumes.

## Postgres Fails Health Checks

Symptoms:

- `postgres` is unhealthy in `docker compose ps`.
- API or workers cannot connect to the event store.
- Logs mention authentication, database startup, or schema initialization.

Checks:

```bash
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f postgres
```

Normal reset:

```bash
docker compose -f infra/docker/docker-compose.yml down
docker compose -f infra/docker/docker-compose.yml up --build
```

Destructive reset when local volume state is intentionally disposable:

```bash
docker compose -f infra/docker/docker-compose.yml down -v
docker compose -f infra/docker/docker-compose.yml up --build
```

Use `down -v` only when you intentionally want to delete local Postgres data and
other named volumes.

## Connector Worker Cannot Reach Sources

Symptoms:

- Connector logs show refused connections or timeouts.
- No new FactoryEvents appear after startup.
- Protocol diagnostics show a failed read-only connection test.

Checks:

```bash
cd ../Demo-Factory
docker compose ps

cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/connection-profiles
```

The FIP Compose connector worker uses these default local source variables:

```env
DEMO_FACTORY_HOST=host.docker.internal
DEMO_FACTORY_OPCUA_ENDPOINT=opc.tcp://host.docker.internal:4840/freeopcua/server/
DEMO_FACTORY_MQTT_ENDPOINT=mqtt://host.docker.internal:1883
DEMO_FACTORY_BACNET_ENDPOINT=host.docker.internal:47808
CONNECTOR_POLL_INTERVAL_SECONDS=30
CONNECTOR_INTERVAL_SECONDS=30
SENTINEL_RUN_INTERVAL_SECONDS=60
```

If connection profiles are missing in the API, load the checked-in fixture
store or point Compose at it:

```bash
FACTORY_CONNECTION_PROFILES_STORE=/app/packages/test-fixtures/demo-factory-connection-profiles/connection_profiles.json \
  docker compose -f infra/docker/docker-compose.yml up --build
```

Then use the read-only test endpoint for a configured profile:

```bash
curl -X POST http://localhost:8000/connection-profiles/{profile_id}/test
```

Connector diagnostics must remain read-only. Do not troubleshoot by adding
OPC-UA writes, MQTT command publishing, BACnet writes, product disposition, or
QMS/MES integration.

## API Is Not Healthy

Symptoms:

- `curl http://localhost:8000/health` fails.
- The Workbench cannot load platform state.
- OpenAPI docs are not available at `http://localhost:8000/docs`.

Checks:

```bash
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
```

If the API service is not yet part of the Compose stack for the current issue,
use the focused local development loop:

```bash
make api
```

## Workbench Is Not Loading

Symptoms:

- `http://localhost:3000` does not load.
- The Workbench loads but reports API connection errors.
- Protocol diagnostics are unavailable at
  `http://localhost:3000/protocol-diagnostics`.

Checks:

```bash
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
```

For focused Workbench development before the web service is available in
Compose:

```bash
make api
cd apps/web
npm run dev
```

If the API runs on a non-default port:

```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

## Safety Boundary

The local runtime is for read-only connector validation, FactoryEvent
normalization, Process Sentinel behavior, API checks, and Workbench rendering.
It must not perform industrial writeback, arbitrary tag writes, MQTT command
publishing, BACnet writes, product disposition, QMS/MES writeback, or
production CAPA creation.
