# Governed Actions

## Purpose

The Factory Intelligence Platform should help humans make better decisions. It should not silently perform high-impact industrial actions.

A governed action is any recommendation or action that could affect production, quality, maintenance, materials, compliance, or safety.

## MVP Rule

In the MVP, all actions are recommendations. The platform may propose action, but a human must approve or reject it.

Future AI-generated outputs follow the same rule. Model summaries, RCA/CAPA
draft language, investigation suggestions, similar-event matches, and drift
explanations are advisory decision support. They must be tied to evidence,
shown for human review, and routed through governed recommendation states before
any high-impact action is considered.

## Action Categories

### Low Impact

Examples:

- Add note to detection
- Generate RCA draft
- Mark evidence as reviewed
- Update local demo state

May be allowed with simple user confirmation.

### Medium Impact

Examples:

- Recommend containment
- Recommend inspection
- Recommend engineering review
- Recommend work order hold in demo state

Requires explicit approval.

### High Impact

Examples:

- Write to MES/QMS/ERP
- Release product
- Quarantine product
- Change machine parameter
- Close deviation
- Create CAPA in production system

Out of scope for MVP except as simulated recommendations.

## Recommendation Requirements

Every recommendation must include:

- Detection ID
- Summary
- Rationale
- Evidence IDs
- Risk level
- Impact category
- Required approval state
- Created timestamp
- Audit trail

## MVP Review API

The simulator-backed demo exposes a human review workflow through the API:

```text
GET /recommendations
GET /recommendations?status=needs_review
GET /recommendations?status=approved
GET /recommendations/{recommendation_id}
GET /recommendations/{recommendation_id}/decisions
GET /recommendations/{recommendation_id}/audit
POST /recommendations/{recommendation_id}/approve
POST /recommendations/{recommendation_id}/reject
POST /recommendations/{recommendation_id}/defer
```

Decision requests include the reviewer and reason:

```json
{
  "reviewer": "quality_engineer",
  "reason": "Evidence supports containment."
}
```

Decision responses include the fields needed for a UI confirmation:

```json
{
  "approval_id": "apr_rec_fill_weight_gradual_drift_approved",
  "recommendation_id": "rec_fill_weight_gradual_drift",
  "reviewer": "quality_engineer",
  "decision": "approved",
  "reason": "Evidence supports containment.",
  "created_at": "2026-05-19T15:10:00Z",
  "timestamp": "2026-05-19T15:10:00Z"
}
```

The demo decision updates local Sentinel state and records an audit event. It
does not execute industrial writeback, create external QMS/MES records, or claim
electronic signature behavior.

Decision endpoints are terminal for the MVP demo. Once a recommendation is
`approved`, `rejected`, or `deferred`, a second decision is rejected with
`409 invalid_recommendation_transition` so the local audit trail remains
unambiguous.

Decision history can be read from:

```text
GET /recommendations/{recommendation_id}/decisions
```

Audit events can be read from:

```text
GET /recommendations/{recommendation_id}/audit
```

These endpoints expose the local simulator-backed decision and audit records for
demo review. They are not validated production audit records, electronic
signatures, or compliance exports.

## Approval States

```text
draft
proposed
needs_review
approved
rejected
deferred
executed
closed
```

## Audit Requirements

Every decision must create an audit event with:

- Actor
- Timestamp
- Entity
- Decision
- Reason
- Before/after state when applicable

## UI Requirements

The UI must make it clear that:

- The system is recommending, not autonomously acting.
- The user is responsible for approval.
- Evidence supports the recommendation.
- The action state is tracked.
- Simulator/demo behavior is labeled.

Workbench UI copy for governed recommendations, decision feedback, and
RCA/CAPA draft language should follow
`docs/demo/DEMO_SAFE_COPY_GUIDELINES.md` so the demo remains advisory,
human-reviewed, and clear that local audit feedback is not a validated
production audit record or electronic signature.

## Future Action Dispatcher

A future production-grade action dispatcher must support:

- Role-based approvals
- Policy checks
- Dry-run mode
- External system adapters
- Transaction logs
- Reversal or cancellation when possible
- Audit exports
- Approval chains

AI agents must not bypass this dispatcher or directly call tools that change
factory state. Early agents should be limited to read-only analysis,
evidence summarization, RCA/CAPA draft support, investigation path suggestions,
similar prior event lookup, and drift signal explanation.
