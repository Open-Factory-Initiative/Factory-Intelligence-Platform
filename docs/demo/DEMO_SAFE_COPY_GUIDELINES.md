# Demo-Safe Copy Guidelines

## Purpose

These guidelines keep the simulator-backed manufacturer demo credible,
manufacturer-readable, advisory, and clear about its boundaries. Use them when
writing Operations Workbench UI copy, API-presented demo strings, runbook text,
empty states, error states, and demo talk tracks.

The demo should help quality, process, manufacturing, plant, and controls
stakeholders understand the investigation workflow without implying root-cause
certainty, production readiness, autonomous action, real plant integration, or
regulatory/compliance status.

## Approved Terms

Use these terms consistently:

| Concept | Approved Terms |
| --- | --- |
| Demo data | simulator-backed demo data, local demo state, deterministic demo scenario, synthetic factory events |
| Process Sentinel | Process Sentinel, advisory Process Sentinel finding, drift detection, simulator-backed Process Sentinel demo |
| Detections | detection, finding, flagged drift, advisory finding, Process Sentinel detection |
| Evidence | evidence timeline, simulator-backed evidence, traceable demo events, supporting evidence, process signal evidence, quality result evidence |
| Recommendations | advisory recommendation, governed recommendation, evidence-backed recommendation, proposed action, recommended containment |
| Human review | human-reviewed decision support, named human reviewer, reviewer and reason, approve/reject/defer |
| Decision feedback | local demo audit feedback, local demo audit trail, decision feedback, stored demo decision |
| RCA/CAPA drafts | RCA/CAPA draft preview, draft investigation language, draft for human review, CAPA placeholder |
| Compliance posture | validation-aware workflow direction, future site validation work would be required before production use |

## Terms And Claims To Avoid

Avoid these terms unless the sentence is explicitly saying not to claim them:

- production-ready
- validated
- GxP-ready
- regulatory approved
- certified
- electronic signature
- validated audit record
- root cause found
- caused by
- autonomous action
- closed-loop control
- automatic containment
- QMS/MES submission
- QMS/MES writeback
- CAPA created
- deviation closed
- product released
- real plant integration
- real plant data
- customer data
- LLM-generated decision

## Recommendation Copy Rules

Recommendation language must stay advisory and human-reviewed:

- Say "recommend", "suggest", "propose", or "route for review".
- Tie recommendations to evidence IDs, detection context, and risk level.
- Include reviewer action language such as "approve, reject, or defer".
- State that the recommendation does not act on equipment, release product, or
  submit external records.
- Avoid "execute", "fix", "resolve", "automatically hold", or "automatically
  create a CAPA" in demo-critical UI copy.

## Evidence And Causality Rules

Evidence copy should explain what supports the finding without overstating
causality:

- Use "supports", "indicates", "is consistent with", "is trending", and
  "matches the demo scenario".
- Avoid saying the system proved root cause.
- Distinguish process signal evidence from quality result evidence.
- Keep source event IDs visible when discussing traceability.
- Say "simulator-backed evidence" when the user is making an important judgment.

## Regulatory And Compliance Rules

The demo must not imply compliance status:

- Say the workflow is "validation-aware" or "audit-friendly" only as future
  direction.
- State that future site validation work would be required before production
  use.
- Treat local audit feedback as a demo trail, not an electronic signature or
  validated production audit record.
- Do not claim GxP readiness, certification, regulatory approval, or production
  validation.

## Sample Microcopy

### Overview

- "Simulator-backed demo data"
- "Current demo context"
- "Open the primary Process Sentinel finding for the demo run."
- "Run `make demo` to prepare the deterministic local scenario."

### Detection Detail

- "Why this was flagged"
- "This is an advisory Process Sentinel finding based on simulator-backed demo
  events."
- "The finding is linked to the demo work order, batch, and affected asset."

### Evidence Timeline

- "Simulator-backed evidence"
- "Read the timeline from oldest to newest to see how process and quality
  context support this advisory finding."
- "No evidence is available for this detection in the current local demo state."

### Recommendation Review

- "Recommendations are advisory decision support."
- "A named human reviewer must approve, reject, or defer this recommendation."
- "This decision does not execute industrial writeback or submit QMS/MES
  records."

### Decision Feedback

- "Demo audit feedback"
- "Local demo audit trail"
- "This is not a validated production audit record or electronic signature."
- "Decision recorded for the simulator-backed recommendation."

### RCA/CAPA Draft

- "RCA/CAPA draft preview"
- "Draft investigation language for human review."
- "This draft is not automatically submitted to QMS or MES."
- "CAPA placeholder"

### Empty States

- "No detections were returned for the current local demo state. Run `make demo`
  and refresh the Workbench."
- "No recommendation is available for the selected demo detection."
- "No RCA/CAPA draft exists for the selected detection. Open the draft from a
  detection detail page after running the demo state."

### API Errors

- "API connection issue"
- "The Workbench could not reach the local simulator-backed API."
- "Confirm the API is running on `http://127.0.0.1:8000` with the demo event
  store and Sentinel state directory."

## Alignment References

Keep these docs aligned with this guidance:

- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md`
- `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md`
- `docs/demo/PRE_DEMO_CHECKLIST.md`
- `docs/demo/TROUBLESHOOTING.md`
- `docs/GOVERNED_ACTIONS.md`
- `apps/web/README.md`

When copy changes create a new product claim, route, data need, or compliance
interpretation, create a follow-up issue instead of expanding the demo-critical
scope silently.
