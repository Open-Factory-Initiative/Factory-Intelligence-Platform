# Process Sentinel

Explainable drift detection for FactoryEvents.

Process Sentinel reads accepted unified factory events and creates local,
queryable MVP state:

- `detections.json`
- `evidence.json`
- `recommendations.json`

The API exposes those outputs through:

- `/sentinel/detections`
- `/sentinel/detections/{detection_id}`
- `/sentinel/detections/{detection_id}/evidence`
- `/recommendations`

## Current Runtime Direction

The Dockerized runtime direction is:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Process Sentinel should consume normalized FactoryEvents from storage. It should
not know whether those events originated from Demo-Factory fixtures, legacy
generated local fixtures, or future read-only connectors.

Use `docs/runtime/DOCKER_COMPOSE.md` for the local Docker Compose runtime and
`docs/runtime/TROUBLESHOOTING.md` when Docker, Postgres, connector, API, or
Workbench checks fail.

Runtime storage is selected with `FACTORY_STORAGE_BACKEND`. In Docker, Process
Sentinel should use `FACTORY_STORAGE_BACKEND=postgres` and
`DATABASE_URL=postgresql://postgres:postgres@postgres:5432/factory_intelligence`
so detections, evidence, recommendations, approval decisions, and audit events
are persisted in the shared Postgres store.

## Scheduled Worker Runtime

The scheduled Process Sentinel worker entrypoint is:

```bash
python -m process_sentinel.worker
```

It reads FactoryEvents from the configured runtime event store, runs the
current advisory Process Sentinel rules, and writes detections, evidence items,
recommendations, and supporting state through the configured Sentinel state
store. The run interval is controlled by `SENTINEL_RUN_INTERVAL_SECONDS`, with
`SENTINEL_INTERVAL_SECONDS` retained as a backwards-compatible fallback.

For a one-shot local worker run against JSONL state:

```bash
PYTHONPATH=packages/factory-events:services/simulator:services/ingestion:services/process-sentinel:services/api \
FACTORY_STORAGE_BACKEND=jsonl \
FACTORY_EVENTS_STORE=.local/storage/events.jsonl \
SENTINEL_STATE_DIR=.local/storage/sentinel \
python -m process_sentinel.worker --once
```

## Focused Development

From the repository root:

```bash
make sentinel-run
```

Or run the service module directly:

```bash
python -m process_sentinel.cli --events-store .local/storage/events.jsonl --state-dir .local/storage/sentinel
```

## MVP Detection Assumptions

The MVP rules are deterministic and explainable. They are designed for local
development and reviewable behavior, not production release decisions.

- `normal` should not produce drift findings or high-severity false positives.
- `gradual_drift` should produce a medium-severity quality drift detection when
  recent `fill_weight` measurements are at least `2.0` grams above the baseline
  window.
- `sudden_excursion` should produce a high-severity process excursion detection
  when `filler_nozzle_pressure` exceeds the MVP control limit of `2.6`.
- Findings include evidence items with `source_event_ids` so contributors can
  trace each finding back to accepted FactoryEvents.
- Evidence items also carry severity, relevance score, and related asset,
  batch, and work order IDs derived from their source events.
- Process Sentinel recommendations remain advisory and require human review.
- Process Sentinel does not perform autonomous action, equipment writeback,
  product disposition, or QMS/MES updates.

## Current Limitations

- The rules use fixed MVP thresholds instead of learned limits.
- The local state store is JSON file based for development.
- The API makes findings queryable, but this is not a validated production
  audit trail.
