# API Service

FastAPI shell for the Factory Intelligence Platform MVP.

For the Docker Compose runtime, start Demo-Factory first and then start FIP
using `docs/runtime/DOCKER_COMPOSE.md`. Use
`docs/runtime/TROUBLESHOOTING.md` for Docker daemon, port, Postgres, connector,
API, and Workbench failures.

Runtime storage is selected with `FACTORY_STORAGE_BACKEND`. Docker services
should use:

```env
FACTORY_STORAGE_BACKEND=postgres
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence
```

JSONL storage remains available for lightweight local tests.

`GET /health` reports runtime metadata that the Workbench uses for status and
recovery copy:

- `source_mode` - default `external_demo_factory`, meaning source readings are
  expected to come from Demo-Factory or local protocol sources outside this API.
- `storage_backend` - `postgres` in Docker, or `jsonl` for lightweight local
  tests.
- `connector_mode` - default `read_only`, matching the MVP safety boundary.

The older `simulator_backed` health field is retained only as a deprecated
compatibility field and is always `false`. New clients should use
`source_mode`, `storage_backend`, and `connector_mode`.

The API currently exposes:

- Health and event query endpoints.
- Read-only domain context endpoints for sites, areas, equipment, process
  signals, batches, quality results, deviations, alerts, and investigations.
- `POST /context/questions` for deterministic browser-safe context answers.
- Local connection profile CRUD endpoints for OPC-UA, MQTT, and BACnet
  definitions.
- Process Sentinel detections, evidence, recommendations, and RCA/CAPA draft
  endpoints over the configured runtime event store.
- Governed recommendation review endpoints, including status-filtered
  recommendation lists, decision history, and local audit events.

## Connection Profile API

Connection profiles are stored locally in JSON for the development stack. The
default store is:

```text
.local/storage/connection_profiles.json
```

Override it with:

```bash
FACTORY_CONNECTION_PROFILES_STORE=.local/storage/connection_profiles.json
```

Endpoints:

- `POST /connection-profiles` - create a validated profile.
- `GET /connection-profiles` - list browser-facing profiles.
- `GET /connection-profiles/{profile_id}` - read one browser-facing profile.
- `PUT /connection-profiles/{profile_id}` - replace an existing profile.
- `POST /connection-profiles/{profile_id}/disable` - mark a profile disabled.
- `POST /connection-profiles/{profile_id}/test` - run a deterministic
  read-only connection diagnostic.
- `DELETE /connection-profiles/{profile_id}` - remove a local profile.

Requests are validated with the shared `ProtocolConnectionProfile` schema from
`packages/factory-events`. Browser-facing responses redact secret and
certificate reference names. They preserve whether a reference is configured and
its purpose, but they do not return the configured reference string.

Creating, updating, disabling, deleting, or testing a profile does not start
protocol ingestion.

The test endpoint currently uses fake protocol clients so API behavior is
deterministic before live adapter work lands. It validates the stored profile,
skips disabled profiles, simulates unreachable endpoints for readable failure
results, and returns protocol-specific diagnostics without raw credentials,
tokens, private keys, certificates, or configured secret/certificate reference
names. The diagnostic is limited to read-only operations such as connecting,
reading configured OPC-UA nodes, subscribing to configured MQTT topic filters,
or reading configured BACnet objects.

Adapter polling, live protocol sessions, tag browsing, and ingestion workers are
tracked as separate follow-up work.

## Context Question API

`POST /context/questions` accepts a single `question` string and returns a
deterministic answer with `confidence`, source links, and optional suggested
questions. V1 uses keyword intent matching over existing API data only:

- Current site, area, line, asset, batch, work order, and product context.
- Active Process Sentinel detection count and highest-priority detection.
- Evidence summaries explaining why the primary detection was flagged.
- Pending recommendation count and recommendation status.
- Browser-safe API, source, connector, storage, and connection profile health.

Unsupported questions return `confidence: "unsupported"` and example questions
instead of guessing. The endpoint does not call an LLM, AI SDK, model gateway,
RAG index, external provider, or hidden data source.

## Governed Recommendation Audit Reads

The local MVP API records governed recommendation decisions and local audit
events when a reviewer approves, rejects, or defers a recommendation. These
endpoints expose that local demo trail:

- `GET /recommendations?status=needs_review` - list pending review items.
- `GET /recommendations/{recommendation_id}/decisions` - read reviewer,
  decision, reason, timestamp, and recommendation ID for stored decisions.
- `GET /recommendations/{recommendation_id}/audit` - read local audit event
  metadata and before/after decision details for the recommendation.

These records are useful for the Process Sentinel Workbench demo, but they are
not a validated production audit record, electronic signature, or QMS/MES
integration.

## Local Web CORS

The API enables local Workbench browser calls from these default origins:

```text
http://127.0.0.1:3000
http://localhost:3000
http://127.0.0.1:3001
http://localhost:3001
```

Override the comma-separated list with `FACTORY_API_CORS_ORIGINS` when testing a
different local web origin. This is intended for local Workbench development so
client-side recommendation decisions can call the API directly.

Example:

```bash
uvicorn factory_api.main:app --reload --app-dir services/api
```
