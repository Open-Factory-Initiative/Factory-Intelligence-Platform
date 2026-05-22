# Operations Workbench Information Architecture

## Purpose

This document defines the minimum Operations Workbench information architecture
for the manufacturer-facing Process Sentinel demo. It keeps the Workbench aligned
to the 8-10 minute investigation workflow instead of expanding into a production
enterprise application.

The IA supports this path:

```text
Overview
-> Detections
-> Detection Detail with embedded Evidence Timeline
-> Recommendation Review
-> RCA/CAPA Draft
-> Documentation-only Demo Runbook/Help
```

## IA Decisions

### Evidence Timeline

The Evidence Timeline stays embedded in Detection Detail for the demo-critical
slice. It should not become a separate route yet because the talk track needs
reviewers to move directly from a finding to supporting evidence without
learning a deeper investigation workspace.

Follow-up work may add evidence drilldown or source-event detail routes, but
that should be tracked separately and should not block the manufacturer demo.

### Demo Runbook/Help

Demo Runbook/Help remains documentation-only for this slice. The current
runbooks under `docs/demo/` are sufficient for setup, rehearsal, and presenter
guidance. An in-app help panel would add navigation and maintenance surface that
is not needed for the 8-10 minute demo.

### Navigation Boundary

Primary navigation remains small and manufacturer-readable:

- Overview
- Detections
- Recommendations
- RCA/CAPA Draft

Do not add demo-critical navigation for production workspaces, multi-site
administration, auth/RBAC, connector configuration, model management, global
search, or enterprise settings.

## Minimum Route Structure

| Route or Surface | Page Name | Demo IA Role |
| --- | --- | --- |
| `/` | Overview | Orient the viewer to the site, line, work order, active finding, and pending recommendation. |
| `/detections` | Detections | Show the short Process Sentinel finding queue for the demo run. |
| `/detections/{detection_id}` | Detection Detail | Explain what was flagged, where it applies, and show the embedded Evidence Timeline. |
| Embedded in Detection Detail | Evidence Timeline | Show traceable process and quality evidence without adding a separate route. |
| `/recommendations` | Recommendations | Provide a general governed recommendation review entry point. |
| `/recommendations?detection_id={detection_id}` | Recommendation Review | Review the recommendation linked to the selected detection and record a human decision. |
| `/rca-capa-draft` | RCA/CAPA Draft | Preview the first available demo RCA/CAPA draft. |
| `/rca-capa-draft?detection_id={detection_id}` | RCA/CAPA Draft | Preview the draft tied to the selected detection. |
| `docs/demo/*.md` | Demo Runbook/Help | Provide setup, talk track, screen map, troubleshooting, and rehearsal guidance outside the app. |

## Page Requirements

| Page | Purpose | Primary Action | Secondary Actions | Required API/Data | Empty State | Loading State | Error State | Demo Copy | Accessibility Considerations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Overview | Establish the local demo context and point to the most important finding. | Open the primary detection. | Scan active detections, pending recommendations, site, area, work order, product, and asset context. | `GET /health`, `GET /sites`, `GET /areas`, `GET /equipment`, `GET /batches`, `GET /sentinel/detections`, `GET /recommendations`. | Explain that no active demo detection is available and direct the user to rerun `make demo`. | Use `LoadingState` with readable "Loading demo overview" language. | Use `ApiConnectionBanner` or `ErrorState` with local API recovery guidance. | Use "Simulator-backed demo data" and "Current demo context." | Keep the primary CTA keyboard reachable; expose status counts as text, not only color. |
| Detections | Present a short Process Sentinel queue for the demo run. | Open a detection detail page. | Compare severity, confidence, status, time window, work order, and related assets. | `GET /sentinel/detections`. | State that no detections were returned for the current local demo state. | Use `LoadingState` for the detections list. | Explain that detections could not be loaded from the local API. | Use "Process Sentinel detections from the local demo run." | Detection cards need semantic links and readable badge text. |
| Detection Detail | Explain the selected finding and keep evidence close to the finding. | Review the embedded Evidence Timeline. | Navigate to Recommendation Review or RCA/CAPA Draft for the same detection. | `GET /sentinel/detections/{detection_id}`, `GET /sentinel/detections/{detection_id}/evidence`. | If evidence is empty, state that no evidence is available for the selected detection. | Use route-level `LoadingState` for detection detail. | Show detection-not-found or API connection recovery guidance. | Use "Why this was flagged" and "Simulator-backed evidence." Avoid root-cause certainty. | Keep heading order clear; evidence rows need readable labels for score, assets, batches, work orders, and source event IDs. |
| Evidence Timeline | Show traceable evidence for the detection without adding a separate route. | Read process and quality evidence in chronological order. | Use source event IDs and context fields to explain traceability. | `GET /sentinel/detections/{detection_id}/evidence`. | Keep the empty evidence message inside Detection Detail. | Covered by Detection Detail loading state. | Covered by Detection Detail error state. | Use "traceable demo events" and "baseline versus recent fill weight." | Timeline order should be conveyed by text and document order, not only visual styling. |
| Recommendations | Provide a direct entry point to governed recommendation review. | Open or review the selected recommendation. | Move to the linked RCA/CAPA Draft after decision review. | `GET /recommendations`, `GET /recommendations/{recommendation_id}`. | Explain that no recommendation is available for the selected detection. | Use `LoadingState` for the recommendation page. | Show recommendation-not-found or local API recovery guidance. | Use "Recommendations are advisory decision support." | Form controls and workflow links need accessible names and clear focus order. |
| Recommendation Review | Make human review visible before any high-impact action is considered. | Approve, reject, or defer with reviewer and reason. | Review risk level, linked evidence IDs, refreshed status, and local demo audit feedback. | Recommendation decision POST endpoints, `GET /recommendations/{recommendation_id}`, future reads from `GET /recommendations/{recommendation_id}/decisions` and `GET /recommendations/{recommendation_id}/audit`. | Disable decision workflow if no recommendation is loaded. | Use button pending states during decision submit. | Show a readable decision failure message without losing reviewer input. | Use "governed recommendation", "human reviewer", and "local demo audit trail." | Buttons must be reachable by keyboard; decision result text must not rely on color alone. |
| RCA/CAPA Draft | Preview draft investigation language generated from the demo detection and recommendation. | Copy or review the draft language. | Return to the linked detection or recommendation. | `GET /reports/rca-capa-drafts/{detection_id}`, fallback detection list from `GET /sentinel/detections`. | Explain that no draft exists for the selected detection and suggest opening from a detection detail page. | Use `LoadingState` for the draft preview. | Show draft-not-found or local API recovery guidance. | Use "draft investigation language" and "requires human review." | Draft sections need headings and the copy control needs a clear accessible name. |
| Demo Runbook/Help | Give presenters setup, rehearsal, screen map, and troubleshooting guidance outside the app. | Open documentation before or during rehearsal. | Use troubleshooting and pre-demo checklist docs. | No app API dependency. | Not applicable. | Not applicable. | Not applicable. | Use docs language that keeps the demo simulator-backed and not production validated. | Documentation should use headings, lists, and copyable commands. |

For approved terms, claims to avoid, and sample microcopy, use
`docs/demo/DEMO_SAFE_COPY_GUIDELINES.md`.

## Demo-Critical Scope Rejections

The following are intentionally not part of the demo-critical IA:

- Production enterprise IA.
- Multi-site administration.
- Auth/RBAC and user/role settings.
- Connector or integration configuration.
- Global search.
- Mobile app IA.
- Model gateway, RAG, agents, model registry, or AI governance screens.
- Production validation, e-signature, or compliance-package workflows.
- Direct industrial writeback, product disposition, deviation closure, or
  automatic CAPA creation.

## API/Data Follow-Up Policy

The current Workbench API client is sufficient for this IA. If a proposed page
or panel requires new API data, create a follow-up issue instead of silently
adding it to the demo-critical UI scope.

Known future candidates:

- Source event drilldown from evidence timeline rows.
- Persisted decision/audit history display in the recommendation page.
- Demo context summary endpoint for the Overview page.
- Optional in-app help panel if documentation-only help proves insufficient
  during rehearsals.

## Alignment Checks

Before changing the Workbench IA, compare the change against:

- `docs/demo/MANUFACTURER_DEMO_USER_JOURNEY.md`
- `docs/demo/MANUFACTURER_DEMO_RUNBOOK.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `apps/web/app/layout.tsx`
- `apps/web/e2e/operations-workbench-demo.spec.ts`

Any route or label mismatch should become a small follow-up issue unless it is
required to keep the current 8-10 minute demo coherent.
