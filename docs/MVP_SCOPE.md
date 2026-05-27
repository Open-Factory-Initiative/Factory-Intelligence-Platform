# MVP Scope

## MVP Name

Process Sentinel Vertical Slice

## Goal

Create a local Factory Intelligence Platform slice that consumes external
Demo-Factory protocol data through read-only connectors, normalizes observations
into FactoryEvents, detects quality/process drift, explains it with evidence,
and routes a governed recommendation to a human.

## MVP Flow

```text
1. Start Demo-Factory separately.
2. Start the FIP Docker Compose stack.
3. Read-only connector worker consumes configured protocol sources.
4. Ingestion service validates and stores FactoryEvents.
5. Process Sentinel evaluates recent process windows.
6. Drift detection creates a detection.
7. Evidence service builds a timeline.
8. Recommendation service creates a proposed action.
9. User reviews recommendation in web UI.
10. User approves, rejects, or defers.
11. System writes audit event.
12. System creates RCA/CAPA draft.
```

## In Scope

### External Source Fixtures

- Demo-Factory runs outside this repository.
- OPC-UA, MQTT, and BACnet fixture endpoints are configured through read-only
  connection profiles.
- Source readings are normalized into FactoryEvents before Process Sentinel
  consumes them.

### Data Model

- Site
- Area
- Line
- Asset
- Tag / signal
- Work order
- Material lot
- Process measurement
- Quality measurement
- Detection
- Evidence item
- Recommendation
- Approval decision
- Audit event

### Backend

- Health endpoint
- Event ingest endpoint
- Event query endpoint
- Detection query endpoint
- Evidence query endpoint
- Recommendation review endpoint
- Report draft endpoint

### UI

- Overview dashboard
- Detection list
- Detection detail
- Evidence timeline
- Recommendation approval panel
- RCA/CAPA draft preview

### Testing

- Unit tests for drift rules
- Unit tests for schema validation
- Integration tests for ingestion → storage
- API tests for core endpoints
- Playwright e2e test for full user workflow

### Documentation

- Setup
- Architecture
- Data contracts
- Testing
- Contribution guide
- Learning log

## Out Of Scope

- Industrial write connectors
- Real MQTT command publishing
- Real QMS writeback
- User authentication
- Multi-tenant support
- Cloud deployment
- Enterprise-grade observability
- Large language model decision autonomy
- Local Model Gateway implementation
- Site-specific RAG indexes
- SLM/LLM training or fine-tuning pipeline
- Model registry and model promotion workflow
- Site AI Validation Package implementation
- Production industrial control

AI/model work remains post-MVP expansion. The MVP may use deterministic rules
and human-reviewed recommendation language, but it should not depend on an LLM,
fine-tuned model, RAG index, or validation package to complete the first
read-only connector and Docker Compose runtime.

## MVP Milestones

### Milestone 1: Repo Foundation

- Monorepo structure
- Local dev commands
- CI placeholder
- Docs baseline

### Milestone 2: Shared Event Contracts

- Event schemas
- Sample events
- Contract tests

### Milestone 3: External Source Fixtures

- Demo-Factory fixture assumptions
- OPC-UA/MQTT/BACnet connection profiles
- Redacted connection diagnostics

### Milestone 4: Ingestion + Storage

- Validate events
- Persist events
- Query events

### Milestone 5: Process Sentinel

- Drift rules
- Detections
- Evidence windows

### Milestone 6: Governed Recommendations

- Recommendation states
- Approval decisions
- Audit trail

### Milestone 7: Web Workbench

- Detection overview
- Evidence timeline
- Approval UI
- RCA/CAPA preview

### Milestone 8: E2E + Docs

- Playwright scenario
- Test documentation
- Architecture validation
