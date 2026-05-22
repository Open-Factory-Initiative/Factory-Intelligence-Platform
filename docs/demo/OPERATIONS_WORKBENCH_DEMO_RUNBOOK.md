# Operations Workbench Demo Runbook

## Purpose

This runbook is the Workbench-focused checklist for the simulator-backed
Process Sentinel demo. It covers the local browser flow that lets a reviewer see
factory context, inspect a detection, read the evidence timeline, review a
governed recommendation, record a human decision, and preview an RCA/CAPA draft.

All content is simulator-backed demo data. The visible Workbench label is
`Simulator-backed demo data`, with supporting copy that this is a synthetic
local scenario and not real plant data. It is not production data, a validated
audit record, an electronic signature, or an industrial writeback workflow.

## Start The Demo

From the repository root, prepare deterministic demo state:

```bash
make demo
```

Start the API:

```bash
make api EVENTS_STORE=.local/storage/fill_weight_drift_demo_events.jsonl SENTINEL_STATE_DIR=.local/storage/fill_weight_drift_demo_sentinel
```

Start the Workbench:

```bash
cd apps/web
npm run dev
```

Open:

```text
http://127.0.0.1:3000
```

## Browser Flow

1. Open the overview page and confirm it is labeled `Simulator-backed demo
   data`.
2. Confirm the overview shows the configured API target, `/health` status, and
   simulator-backed demo API source.
3. Confirm the overview shows Greenville Demo Site, current factory context,
   active detections, pending recommendations, and the primary detection CTA.
4. Open `/detections` and confirm the Process Sentinel detection list renders
   from the local API.
5. Open `/detections/det_fill_weight_gradual_drift`.
6. Confirm the detection detail shows severity, confidence, status, time
   window, work order, and related assets.
7. Inspect the evidence timeline and confirm each item shows a readable title,
   timestamp, severity, relevance score, related asset, related batch, related
   work order, and source event IDs.
8. Open the recommendation review page from the detection detail.
9. Enter a demo reviewer and reason, then approve, reject, or defer the
   recommendation.
10. Confirm the decision feedback shows reviewer, decision, reason, timestamp,
   recommendation ID, and updated status.
11. Open the RCA/CAPA draft preview and confirm the problem statement,
    evidence summary, recommended containment, CAPA placeholder, and human
    review requirement are visible.

## Accessibility Baseline

During rehearsal, do a quick keyboard and screen-reader semantics check:

1. Press Tab on the overview page and confirm `Skip to main content` appears.
2. Use Tab to reach primary navigation, `Open detection`, evidence workflow
   links, recommendation decision controls, and RCA/CAPA draft actions.
3. Confirm the recommendation decision buttons remain disabled until reviewer
   and reason fields are filled, then can be triggered from the keyboard.
4. Confirm status, severity, and risk badges include visible text and are not
   explained by color alone.
5. Confirm the evidence timeline reads oldest to newest and each item exposes a
   timestamp, title, description, and related IDs.

Remaining non-blocking accessibility debt: this MVP does not claim WCAG
certification, does not include a full automated accessibility suite, and has
not gone through formal assistive-technology testing across browsers.

## API Recovery Check

If the API is stopped or `NEXT_PUBLIC_API_BASE_URL` points at the wrong port,
the Workbench should show an API connection issue panel rather than raw stack
output. Use the panel to confirm the configured target, then run:

```bash
make demo
make api
```

Restart the Workbench with `NEXT_PUBLIC_API_BASE_URL` only when the API is
intentionally running on a non-default local port.

## Expected Demo IDs

```text
Detection: det_fill_weight_gradual_drift
Recommendation: rec_fill_weight_gradual_drift
Work order: WO-DEMO-1007
Batch: BATCH-DEMO-1007
Primary asset: filler_f_201
```

## Safety Language

Use these phrases while showing the Workbench:

- simulator-backed demo data
- advisory Process Sentinel finding
- human-reviewed decision support
- governed recommendation
- local demo audit feedback
- RCA/CAPA draft preview for human review

Do not claim that the Workbench is production ready, validated for GxP use,
connected to real plant systems, or executing autonomous industrial actions.

## Related Runbooks

- `docs/demo/DEMO_SAFE_COPY_GUIDELINES.md` - approved demo terminology,
  wording to avoid, and sample microcopy for Workbench UI states.
- `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md` - minimum
  Workbench route/page structure, embedded evidence decision, docs-only help
  decision, and page-state requirements.
- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md` - screen-by-screen user
  journey, data dependencies, safety language, risks, and success criteria.
- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md` - full 8-10 minute manufacturer talk
  track and pre-call framing.
- `docs/demo/PRE_DEMO_CHECKLIST.md` - final call-prep checklist.
- `docs/demo/TROUBLESHOOTING.md` - local demo failure recovery.
