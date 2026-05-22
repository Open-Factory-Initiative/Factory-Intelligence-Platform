# Manufacturer Demo User Journey

## Purpose

This document defines the manufacturer-facing 8-10 minute Operations Workbench
demo journey for the simulator-backed Process Sentinel MVP. It is a screen map
for implementation, rehearsal, and review. It keeps the demo focused on one
vertical slice:

```text
Overview
-> Detection List
-> Detection Detail
-> Evidence Timeline
-> Governed Recommendation Review
-> Decision Feedback
-> RCA/CAPA Draft
-> Manufacturer-Facing Summary
```

The journey uses simulator-backed demo data. It is not a production enterprise
UI, a validated audit record, an electronic signature workflow, a real plant
integration, or an AI/model platform demo.

## Demo Boundaries

### In Scope

- Show what happened in the deterministic fill-weight drift scenario.
- Explain why Process Sentinel flagged the drift.
- Show evidence that supports the finding.
- Show the advisory recommendation and the human review gate.
- Show decision feedback from the local demo audit trail.
- Preview an RCA/CAPA draft for human review.
- End with manufacturer feedback questions about investigation fit.

### Out Of Scope

- Authentication/RBAC or enterprise access management.
- Real plant connectors, OPC UA/MQTT production brokers, historians, MES, QMS,
  LIMS, ERP, or CMMS integrations.
- Production validation, GxP readiness claims, electronic signatures, validated
  audit records, or compliance package generation.
- Local Model Gateway, RAG, SLM/LLM training, model registry, AI agents, or
  model governance work.
- Autonomous execution, machine-parameter changes, product release decisions,
  deviation closure, CAPA creation, or QMS/MES writeback.

## Screen Map

| Step | Screen or Moment | User Goal | Required Screen or Component | Backend/API Data | UX Copy and Safety Language | Risks or Confusion To Avoid | Demo Success Criteria |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Overview dashboard | Understand the demo context before opening a finding. | `AppShell`, `DemoDataBadge`, `ApiConnectionBanner`, overview cards, primary detection CTA, `LoadingState`, `ErrorState`, `EmptyState`. | `GET /health`, `GET /sites`, `GET /areas`, `GET /equipment`, `GET /batches`, `GET /sentinel/detections`, `GET /recommendations`. | Show `Simulator-backed demo data`, site, area, work order, affected asset, active detections, and pending recommendations. Use "local demo" and "human-reviewed decision support." | Do not make the app feel like a disconnected mockup. Avoid implying real plant connectivity, production monitoring, or authentication coverage. | Reviewer can identify Greenville Demo Site, Line 2, `WO-DEMO-1007`, `filler_f_201`, one active detection, and one pending recommendation. |
| 2 | Detection list | See the Process Sentinel finding in a short queue. | `DetectionCard`, status/severity badges, detection route link, loading/empty/error states. | `GET /sentinel/detections`. | Use "Process Sentinel detections from the local demo run" and keep severity/confidence readable. | Avoid raw JSON, alarm-wall density, or production alert-management language. | Reviewer can open `det_fill_weight_gradual_drift` from the list and see it is medium severity. |
| 3 | Detection detail | Understand what Process Sentinel flagged and where it applies. | Detection detail page, `DemoDataBadge`, context fields, recommendation link, RCA/CAPA draft link. | `GET /sentinel/detections/{detection_id}`. | Use advisory language such as "Why this was flagged" and avoid saying the finding proves root cause. | Avoid root-cause certainty, quality disposition claims, or language that implies the system is closing an investigation. | Reviewer can explain the finding, affected work order, time window, related assets, confidence, and status. |
| 4 | Evidence timeline | Judge whether the finding is backed by traceable evidence. | `EvidenceTimeline`, evidence cards, source event IDs, related asset/batch/work-order fields. | `GET /sentinel/detections/{detection_id}/evidence`. | Use "Simulator-backed evidence" and "traceable demo events." Explain baseline versus recent fill weight and matching quality-result movement. | Avoid hiding the evidence behind a generic insight. Avoid presenting synthetic evidence as production batch-record evidence. | Reviewer can identify the process signal evidence, quality result evidence, source event IDs, `BATCH-DEMO-1007`, and `WO-DEMO-1007`. |
| 5 | Governed recommendation review | See the proposed action and the required human approval gate. | `RecommendationPanel`, `DecisionForm`, reviewer input, reason input, approve/reject/defer controls. | `GET /recommendations`, `GET /recommendations/{recommendation_id}`, recommendation decision POST endpoints. | Use "Recommendations are advisory decision support" and "A human reviewer must approve, reject, or defer." | Avoid autonomous action language. Avoid implying approval changes machine settings, releases product, or submits records externally. | Reviewer can see the recommendation rationale, linked evidence IDs, risk level, required approval flag, and enabled human decision controls. |
| 6 | Decision feedback | Confirm who reviewed the recommendation, what decision was made, and why. | `DecisionResultCard`, status badge, refreshed recommendation state. | Decision POST response, `GET /recommendations/{recommendation_id}`, future reads from `GET /recommendations/{recommendation_id}/decisions` and `GET /recommendations/{recommendation_id}/audit`. | Use "Demo audit feedback" and "local demo audit trail." State it is not a validated production audit record or electronic signature. | Avoid presenting the local decision as an enterprise audit trail, e-signature, QMS update, or CAPA approval. | Reviewer can see reviewer, decision, reason, timestamp, recommendation ID, and updated status. |
| 7 | RCA/CAPA draft preview | Preview investigation language that a human could refine after the review. | `RcaCapaDraftPreview`, draft sections, copy control, human-review requirement. | `GET /reports/rca-capa-drafts/{detection_id}`. | Use "draft investigation language" and "requires human review." State it does not create or close a CAPA. | Avoid implying automatic RCA, automatic CAPA creation, validated quality record generation, or regulatory approval. | Reviewer can see problem statement, evidence summary, recommended containment, CAPA placeholder, and human review language. |
| 8 | Manufacturer-facing summary | Close the demo by checking whether the workflow matches real investigation needs. | Presenter summary using `MANUFACTURER_DEMO_RUNBOOK.md` discussion prompts; no new production UI required. | No new API dependency; summarize the data already shown in the Workbench. | Use "Would this evidence be enough for your team?", "Who should review this?", and "What would be needed before a site pilot?" | Avoid adding a roadmap detour into auth, AI/model platforms, real connectors, or production validation during the critical demo path. | Stakeholder can state whether the flow matches investigation needs and identify evidence, approval, and integration gaps for post-demo planning. |

## API/Data Checklist

The demo path depends on these local API reads and human-triggered decision
posts:

- `GET /health`
- `GET /sites`
- `GET /areas`
- `GET /equipment`
- `GET /batches`
- `GET /sentinel/detections`
- `GET /sentinel/detections/{detection_id}`
- `GET /sentinel/detections/{detection_id}/evidence`
- `GET /recommendations`
- `GET /recommendations/{recommendation_id}`
- `POST /recommendations/{recommendation_id}/approve`
- `POST /recommendations/{recommendation_id}/reject`
- `POST /recommendations/{recommendation_id}/defer`
- `GET /recommendations/{recommendation_id}/decisions`
- `GET /recommendations/{recommendation_id}/audit`
- `GET /reports/rca-capa-drafts/{detection_id}`

Expected demo IDs:

- Detection: `det_fill_weight_gradual_drift`
- Recommendation: `rec_fill_weight_gradual_drift`
- Work order: `WO-DEMO-1007`
- Batch: `BATCH-DEMO-1007`
- Primary asset: `filler_f_201`

## Copy Requirements

For the canonical terminology list, wording to avoid, and sample microcopy, use
`docs/demo/DEMO_SAFE_COPY_GUIDELINES.md`.

Use these phrases in the demo UI and talk track:

- "simulator-backed demo data"
- "advisory Process Sentinel finding"
- "evidence-backed recommendation"
- "human-reviewed decision support"
- "governed recommendation"
- "local demo audit trail"
- "RCA/CAPA draft preview for human review"
- "future site validation work would be required before production use"

Avoid these claims:

- "validated"
- "regulatory approved"
- "production ready"
- "autonomous control"
- "automatic CAPA"
- "QMS/MES writeback"
- "electronic signature"
- "real plant data"
- "AI agent investigation"

## Demo Success Criteria

The demo is successful when a manufacturer stakeholder can answer:

1. What process drift happened?
2. Why did Process Sentinel flag it?
3. Which evidence supports the finding?
4. What recommendation is proposed?
5. Where does human review happen?
6. What decision feedback is visible?
7. What RCA/CAPA draft language is available for human review?
8. What would need to change before a real site pilot?

## Relationship To Existing Runbooks

- Use `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md` for the timed talk track and
  presenter script.
- Use `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md` for the browser
  checklist.
- Use `docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md` for the
  minimum route/page structure, embedded Evidence Timeline decision, docs-only
  Demo Runbook/Help decision, and page-state requirements.
- Use this document to check that each screen has a clear user goal, required
  component, data dependency, safety language, risk boundary, and success
  criterion.
