# Operations Workbench

Next.js operator-console shell for the Factory Intelligence Platform.

The Workbench is part of the Docker/Demo-Factory runtime path: external
Demo-Factory protocol services feed FIP read-only connectors, which normalize
readings into FactoryEvents for Process Sentinel, the API, and the Workbench.

## Local Startup

Install dependencies:

```bash
npm install
```

Run the app:

```bash
npm run dev
```

Open:

```text
http://127.0.0.1:3000
```

## API Base URL

The Workbench uses two API targets in Docker-aware runtimes:

- `NEXT_PUBLIC_API_BASE_URL` is the browser-visible FastAPI URL shown in the UI
  and used by client-side requests.
- `FIP_API_URL` is the server-side container-to-container API URL used by
  server-rendered Next.js requests.

Default:

```text
http://127.0.0.1:8000
```

Override without code changes:

```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

When running through Docker Compose, keep the public URL pointed at the host
published API port and use the Compose service name for server-side requests:

```text
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
FIP_API_URL=http://api:8000
```

## Runtime Direction

Use `../../docs/runtime/DOCKER_COMPOSE.md` for the detailed local runtime guide
and `../../docs/runtime/TROUBLESHOOTING.md` when Docker, API, or Workbench
startup fails.

Start Demo-Factory separately from its sibling checkout:

```bash
cd ../../Demo-Factory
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

Before opening a runtime PR, use the composed smoke path to verify that the API
and Workbench render against the Docker stack:

```bash
make compose-smoke
```

The smoke target uses `http://localhost:18000` for the FIP API and
`http://localhost:13000` for the FIP Workbench so it can run beside the full
Demo-Factory stack.

The Workbench expects the API health endpoint to describe the active runtime
with `source_mode`, `storage_backend`, and `connector_mode`. In the Docker path,
that means external Demo-Factory/local protocol sources, Postgres-backed state,
and read-only connector behavior. Empty detection, evidence, recommendation, or
RCA/CAPA draft panels should be treated as missing runtime data until
Demo-Factory, FIP Compose, connector ingestion, and Process Sentinel have all
run.

The overview dashboard includes a deterministic context question form that
posts to `POST /context/questions`. It answers only from current browser-safe
API data such as domain context, Sentinel detections, evidence,
recommendations, runtime health, and connection profile summaries. It does not
call an LLM, AI SDK, model gateway, RAG index, or external provider.

For focused Workbench development outside the full Compose stack, run the API
directly from the repository root:

```bash
make api
```

## Routes

- `/` - overview dashboard
- `/process-sentinel` - Process Sentinel workflow entry point
- `/connections` - OPC-UA, MQTT, and BACnet profile management with redacted
  credential references
- `/protocol-diagnostics` - read-only connection health and mapping diagnostics
- `/tag-source-browser` - read-only source inventory and FactoryEvent context
- `/detections` - Process Sentinel detection list
- `/detections/{detection_id}` - detection detail with evidence timeline
- `/recommendations` - governed recommendation review
- `/rca-capa-draft` - draft investigation preview

## Safety Boundary

The Workbench must not expose industrial writeback, arbitrary tag writes,
product disposition, QMS/MES writeback, or production CAPA creation. Local
Docker and Demo-Factory validation is not a production-readiness, validated-use,
electronic-signature, or compliance claim.

## Related Docs

- `../../docs/runtime/DOCKER_COMPOSE.md`
- `../../docs/runtime/TROUBLESHOOTING.md`
- `../../docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `../../docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `../../docs/demo/TROUBLESHOOTING.md`

## Checks

```bash
npm run lint
npm run typecheck
npm test
npm run build
```
