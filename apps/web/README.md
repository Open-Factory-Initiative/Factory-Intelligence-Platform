# Operations Workbench

Next.js operator-console shell for the simulator-backed Process Sentinel demo.
The shell uses a Demo Factory-style steel, dark-nav, and teal-accent palette,
and the Workbench reads from the local FastAPI backend through a small typed
API client in `lib/api-client.ts`.

## Local Startup

Install dependencies from this directory:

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

The frontend reads the local FastAPI backend URL from
`NEXT_PUBLIC_API_BASE_URL`.

Default:

```text
http://127.0.0.1:8000
```

Override without code changes:

```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

The API allows the local Workbench origins needed for browser-side demo actions
by default. Override the comma-separated `FACTORY_API_CORS_ORIGINS` value when
running the API on different local web origins.

The API client currently covers:

- `GET /health`
- `GET /connection-profiles`
- `POST /connection-profiles`
- `PUT /connection-profiles/{profile_id}`
- `POST /connection-profiles/{profile_id}/test`
- `GET /sites`
- `GET /areas`
- `GET /equipment`
- `GET /batches`
- `GET /sentinel/detections`
- `GET /sentinel/detections/{detection_id}`
- `GET /sentinel/detections/{detection_id}/evidence`
- `GET /recommendations`
- `GET /recommendations/{recommendation_id}`
- `GET /recommendations/{recommendation_id}/decisions`
- `GET /recommendations/{recommendation_id}/audit`
- `POST /recommendations/{recommendation_id}/approve`
- `POST /recommendations/{recommendation_id}/reject`
- `POST /recommendations/{recommendation_id}/defer`
- `GET /reports/rca-capa-drafts/{detection_id}`

The Overview page shows the configured API target, `/health` status, and
simulator-backed demo source so a presenter can confirm the browser is reading
from the expected local backend.

When the backend is unavailable, the demo pages render a readable API connection
message instead of failing silently. The recovery panel shows the configured
target and prompts the presenter to run `make demo`, start the API with
`make api`, and restart the Workbench with `NEXT_PUBLIC_API_BASE_URL` if the API
is running on a non-default port.

## Routes

The shell uses a persistent sidebar with an embedded status strip instead of a
horizontal top bar. Existing Sentinel demo routes remain available, and the
sidebar includes Connections, Protocol Diagnostics, and Tag/Source Browser
pages. Those surfaces do not add production writeback controls.

- `/` - Factory overview dashboard with site, line, asset, work order, product,
  active detection count, pending recommendation count, and primary detection CTA
- `/connections` - OPC-UA, MQTT, and BACnet connections page with a title,
  top-right add button, table, modal profile definition form, display-name link
  to reopen the modal with prefilled values, reference-only credential fields,
  disabled profile support, local validation feedback, current health state,
  and test-connection diagnostics that do not start ingestion or industrial
  writeback
- `/tag-source-browser` - Read-only tag/source browser with compact filters,
  filtered summary counts, Source/Connection/Asset/FactoryEvent/Flat grouping
  modes, duplicate source consolidation by default, and a source details drawer;
  redacts credential details and links mapped rows to normalized FactoryEvent
  context when an event is available
- `/detections` - Process Sentinel detection list with summary, severity,
  confidence, status, time window, work order, related assets, and detail links
- `/detections/{detection_id}` - Read-only Process Sentinel detection detail
  with a plain-English `Why this was flagged` explanation, API-backed evidence
  timeline, evidence severity/context fields, recommendation review link, and
  RCA/CAPA draft link
- `/recommendations` - Governed recommendation review panel with reviewer,
  reason, approve/reject/defer controls, and decision feedback
- `/recommendations?detection_id={detection_id}` - Recommendation review scoped
  to the selected Process Sentinel detection
- `/rca-capa-draft` - RCA/CAPA draft preview for the first available demo detection
- `/rca-capa-draft?detection_id={detection_id}` - RCA/CAPA draft preview
  scoped to the selected Process Sentinel detection

The shell labels all demo content as simulator-backed data and states that the
scenario is synthetic local data, not real plant data. The pages include loading
states, empty states, and simple user-readable API error states. Empty and
missing demo-data states show a short `Next step:` line so a presenter can
recover without treating local setup drift as a product failure.

## Governance Decision Feedback

After a reviewer approves, rejects, or defers a recommendation, the Workbench
shows the reviewer, decision, reason, timestamp, recommendation ID, and refreshed
recommendation status without requiring a page refresh. This feedback is a demo
audit trail from the decision POST response, not a validated production audit
record, electronic signature, or external QMS/MES writeback.

The backend also exposes simulator-backed read endpoints for a recommendation's
local decision history and local audit events. The current page still uses the
POST response for immediate feedback, but future Workbench updates can reload
the persisted demo audit trail from the API without changing the governed
decision workflow.

## RCA/CAPA Draft Preview

The RCA/CAPA draft page loads draft investigation language from
`GET /reports/rca-capa-drafts/{detection_id}`. Detection and recommendation
pages link to it with the selected `detection_id`, and the page shows title,
problem statement, evidence summary, recommended containment, and CAPA
placeholder sections. The copy button copies a plain-text draft for demo review.

The draft is marked as demo-generated decision support that requires human
review. It does not create a CAPA, claim validation status, or submit records to
QMS or MES.

## Manual API Check

In one terminal, prepare and run the backend demo API:

```bash
make demo-reset
make demo-data
make demo-ingest
make demo-sentinel-run
make api
```

In another terminal, run:

```bash
cd apps/web
npm run dev
```

Then open `http://127.0.0.1:3000` and verify Overview, Detections,
Recommendations, and RCA/CAPA Draft render against the configured API base URL.
For the Workbench-focused browser checklist, see
`../../docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`. For the
manufacturer-facing 8-10 minute checklist, talk track, demo boundaries, and
feedback prompts, see `../../docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`.
For local demo failure recovery, see
`../../docs/demo/TROUBLESHOOTING.md`.

## Checks

```bash
npm run lint
npm run typecheck
npm test
npm run build
```

## Demo Smoke Test

The local Playwright smoke test starts the demo API and Workbench, prepares the
deterministic simulator-backed demo state, and walks the Operations Workbench
demo path in a browser:

```bash
npx playwright install chromium
npm run test:e2e
```

From the repository root, the same smoke test is available as:

```bash
make test-e2e
```

The smoke test covers overview, detections, detection detail, evidence timeline,
governed recommendation review, approve/reject/defer decision feedback, and
RCA/CAPA draft preview. It is currently a reliable local test; GitHub Actions
integration is tracked in follow-up issue #165.
