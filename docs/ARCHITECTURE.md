# Architecture

## Purpose

The Factory Intelligence Platform is an open-source Factory Intelligence Layer for manufacturing operations. It connects factory data, normalizes events, detects operational and quality risk, supports investigation workflows, and enables governed human-approved action.

The platform should be modular enough for contributors to use individual components while still supporting a complete end-to-end workflow.

## Architectural Goals

1. **Open-source and inspectable**
2. **External-source local development**
3. **Interoperable with industrial systems**
4. **Evidence-backed recommendations**
5. **Human-governed actions**
6. **Strong testing and documentation**
7. **Clear separation of concerns**
8. **Composable services**
9. **No direct real-world writeback in the MVP**
10. **Educational for contributors**

## MVP Architecture

```mermaid
flowchart LR
  %% =====================================================
  %% External systems
  %% =====================================================
  subgraph EXT["Pilot Factory Systems"]
    DELTAV["DeltaV<br/>via OPC-UA"]
    PLC["PLC / SCADA<br/>via OPC-UA"]
    HIST["Historian<br/>PI, Canary, IP.21, Aspen, or CSV export"]
    DOCS["Documents<br/>SOPs, batch records, deviation reports,<br/>manuals, P&amp;IDs"]
    QMS_OPT["QMS / Deviation System<br/>optional read-only or export"]
    CMMS_OPT["CMMS / Work Orders<br/>optional read-only or export"]
  end

  %% =====================================================
  %% Ingestion and normalization
  %% =====================================================
  subgraph INGEST["MVP Ingestion Layer"]
    OPCUA["OPC-UA Connector<br/>DeltaV, PLCs, skids"]
    HIST_CONN["Historian / CSV Connector"]
    DOC_INGEST["Document Ingestion Pipeline<br/>parse, classify, chunk, embed"]
    MAP["Asset and Tag Mapping<br/>equipment, process area, batch, tag context"]
    VALIDATE["Source Validation<br/>units, timestamps, quality codes, schemas"]
  end

  %% =====================================================
  %% MVP data layer
  %% =====================================================
  subgraph DATA["MVP Data Layer"]
    PG["PostgreSQL<br/>users, cases, configs, approvals"]
    TS["TimescaleDB<br/>process history, events, drift windows"]
    VEC["pgvector<br/>document and prior-event retrieval"]
    OBJ["Object Store<br/>documents, evidence packs, exports"]
    AUDIT_STORE["Immutable Audit Store<br/>append-only audit records"]
  end

  %% =====================================================
  %% Core services
  %% =====================================================
  subgraph CORE["Factory Intelligence Platform MVP Core"]
    API["Platform API"]
    AUTH["Identity and RBAC"]
    ASSET["Asset Context Service"]
    EVENT["Time-Series and Event Service"]
    KNOW["Knowledge Retrieval Service"]
    CASE["Investigation / Case Service"]
    APPROVAL["Human Approval Service"]
    AUDIT["Audit and Governance Service"]
  end

  %% =====================================================
  %% MVP product module
  %% =====================================================
  subgraph PRODUCT["MVP Product Module"]
    PS["Process Sentinel<br/>quality drift detection<br/>abnormal trend detection<br/>deviation investigation support"]

    MEM_SEED["Manufacturing Memory Seed<br/>prior events, known issues,<br/>investigation outcomes"]

    INVEST["Investigation Copilot<br/>context builder, hypothesis generator,<br/>evidence summarizer"]

    REC["Recommendation Builder<br/>next-best actions,<br/>evidence-backed rationale,<br/>approval requirement"]
  end

  %% =====================================================
  %% Human workflow
  %% =====================================================
  subgraph HUMAN["Human Workflow"]
    UI["Factory Intelligence Platform Web App<br/>investigation workspace"]
    EVIDENCE["Evidence Panel<br/>trends, alarms, documents, prior cases"]
    OUTPUT["Investigation Output<br/>summary, likely causes,<br/>recommended next steps"]
    APPROVAL_Q["Human Approval Queue"]
    REPORT["Evidence Pack / PDF Export"]
    AUDIT_UI["Audit Explorer"]
  end

  %% External to ingestion
  DELTAV --> OPCUA
  PLC --> OPCUA
  HIST --> HIST_CONN
  DOCS --> DOC_INGEST
  QMS_OPT --> DOC_INGEST
  CMMS_OPT --> DOC_INGEST

  %% Ingestion to data
  OPCUA --> MAP
  HIST_CONN --> MAP
  DOC_INGEST --> MAP
  MAP --> VALIDATE

  VALIDATE --> TS
  VALIDATE --> PG
  DOC_INGEST --> VEC
  DOC_INGEST --> OBJ

  %% Data to services
  PG --> API
  TS --> EVENT
  VEC --> KNOW
  OBJ --> KNOW
  AUDIT_STORE --> AUDIT

  API --> AUTH
  API --> ASSET
  API --> EVENT
  API --> KNOW
  API --> CASE
  API --> APPROVAL
  API --> AUDIT

  %% Product module
  API --> PS
  PS --> EVENT
  PS --> ASSET
  PS --> CASE
  PS --> INVEST

  INVEST --> KNOW
  INVEST --> EVENT
  INVEST --> ASSET
  INVEST --> MEM_SEED
  INVEST --> REC

  MEM_SEED --> KNOW
  REC --> APPROVAL
  REC --> CASE

  %% Human workflow
  UI --> API
  UI --> EVIDENCE
  EVIDENCE --> EVENT
  EVIDENCE --> KNOW
  EVIDENCE --> CASE

  REC --> OUTPUT
  OUTPUT --> UI
  OUTPUT --> APPROVAL_Q
  APPROVAL_Q --> APPROVAL
  APPROVAL --> REPORT
  REPORT --> UI

  AUDIT_UI --> AUDIT

  %% Audit events
  OPCUA -.-> AUDIT
  HIST_CONN -.-> AUDIT
  DOC_INGEST -.-> AUDIT
  PS -.-> AUDIT
  INVEST -.-> AUDIT
  REC -.-> AUDIT
  CASE -.-> AUDIT
  APPROVAL -.-> AUDIT
  UI -.-> AUDIT
  AUDIT --> AUDIT_STORE
```

## Long-Term Architecture

```mermaid
flowchart LR
  %% =========================
  %% Entry points
  %% =========================
  UI["Factory Intelligence Platform Web App"]
  EXT_API["External API / SDK"]

  %% =========================
  %% Platform core
  %% =========================
  subgraph CORE["Factory Intelligence Platform Core"]
    API_GW["API Gateway / Platform API"]
    AUTH["Identity, RBAC, Site Roles"]
    ASSET["Asset Context Service"]
    EVENT_SVC["Alarm, Event, and Time-Series Service"]
    KNOW["Knowledge Retrieval Service"]
    CASE["Case / Investigation Service"]
    APPROVAL["Approval Service"]
    POLICY["Policy and Safety Service"]
    AUDIT["Audit and Governance Service"]
    ADMIN["Admin / Connector Configuration Service"]
  end

  %% =========================
  %% Data and event backbone
  %% =========================
  subgraph DATA["Shared Platform Data and Event Backbone"]
    BUS["Redpanda / Kafka Event Backbone"]
    SCHEMA["Schema Registry"]
    OPDB["PostgreSQL<br/>platform state"]
    TSDB["TimescaleDB<br/>time-series history"]
    VECTOR["pgvector<br/>semantic retrieval"]
    GRAPH["Asset Knowledge Graph"]
    OBJECTS["Object Store<br/>documents, evidence, reports"]
    AUDIT_STORE["Immutable Audit Store"]
  end

  %% =========================
  %% Edge connectors
  %% =========================
  subgraph EDGE["Edge and Enterprise Connectors"]
    OPCUA["OPC-UA Connector<br/>DeltaV, PLCs, skids, SCADA gateways"]
    BACNET["BACnet Connector<br/>BMS, HVAC, utilities, meters"]
    HIST["Historian Connector"]
    MES["MES / Batch Connector"]
    CMMS["CMMS / EAM Connector"]
    ERP["ERP / Materials Connector"]
    QMS["QMS / LIMS Connector"]
    SCHED["Scheduling Connector"]
    DOCS["Document Ingestion Pipeline"]
    VALIDATE["Source Validation and Normalization"]
  end

  %% =========================
  %% Microservice product modules
  %% =========================
  subgraph PRODUCTS["Product Module Microservices"]
    PSVC["Process Sentinel Service<br/>quality drift detection<br/>deviation investigation support"]
    MMSVC["Manufacturing Memory Service<br/>prior event intelligence<br/>known issue library"]
    CASVC["Compliance Assistant Service<br/>CSA support<br/>validation evidence<br/>audit review assistance"]
    MISVC["Maintenance Intelligence Service<br/>asset health context<br/>work-order intelligence<br/>equipment-quality risk"]
    PRSVC["Production Recovery Service<br/>schedule risk<br/>material constraints<br/>line recovery options"]
    FILSVC["Factory Intelligence Layer Service<br/>cross-domain coordination<br/>quality, production, maintenance,<br/>materials, compliance, operations"]
  end

  %% =========================
  %% Workflow and AI runtime
  %% =========================
  subgraph INTEL["Workflow and Intelligence Runtime"]
    TEMPORAL["Temporal<br/>durable workflows"]
    AGENTS["Agent Runtime<br/>LangGraph / typed agents"]
    TOOLS["Scoped Tool Registry"]
    MODEL_GW["Model Gateway"]
    MODELS["Model Providers"]
  end

  %% =========================
  %% Human output/action layer
  %% =========================
  subgraph ACTIONS["Human Review, Output, and Action Layer"]
    OUTPUTS["Recommendations, Evidence Packs,<br/>Deviation Drafts, Work-Order Drafts,<br/>Recovery Plans"]
    APPROVAL_Q["Human Approval Queue"]
    ACTION_ROUTER["Approved Action Router"]
    REPORTS["Reports and Audit Packages"]
    NOTIFY["Notifications"]
    AUDIT_UI["Audit Explorer"]
  end

  %% Entry points
  UI --> API_GW
  EXT_API --> API_GW

  %% Core routing
  API_GW --> AUTH
  API_GW --> ASSET
  API_GW --> EVENT_SVC
  API_GW --> KNOW
  API_GW --> CASE
  API_GW --> APPROVAL
  API_GW --> POLICY
  API_GW --> AUDIT
  API_GW --> ADMIN

  %% Product module routing
  API_GW --> PSVC
  API_GW --> MMSVC
  API_GW --> CASVC
  API_GW --> MISVC
  API_GW --> PRSVC
  API_GW --> FILSVC

  %% Product modules use core services, not raw databases directly
  PSVC --> EVENT_SVC
  PSVC --> ASSET
  PSVC --> KNOW
  PSVC --> CASE

  MMSVC --> KNOW
  MMSVC --> CASE
  MMSVC --> ASSET

  CASVC --> AUDIT
  CASVC --> KNOW
  CASVC --> CASE
  CASVC --> APPROVAL

  MISVC --> ASSET
  MISVC --> EVENT_SVC
  MISVC --> CMMS
  MISVC --> CASE

  PRSVC --> MES
  PRSVC --> ERP
  PRSVC --> SCHED
  PRSVC --> CASE

  FILSVC --> PSVC
  FILSVC --> MMSVC
  FILSVC --> CASVC
  FILSVC --> MISVC
  FILSVC --> PRSVC

  %% Product modules use workflows and agent runtime
  PSVC --> TEMPORAL
  MMSVC --> TEMPORAL
  CASVC --> TEMPORAL
  MISVC --> TEMPORAL
  PRSVC --> TEMPORAL
  FILSVC --> TEMPORAL

  TEMPORAL --> AGENTS
  AGENTS --> TOOLS
  TOOLS --> ASSET
  TOOLS --> EVENT_SVC
  TOOLS --> KNOW
  TOOLS --> CASE
  TOOLS --> APPROVAL
  TOOLS --> AUDIT
  AGENTS --> MODEL_GW
  MODEL_GW --> MODELS

  POLICY --> TOOLS
  POLICY --> AGENTS

  %% Connectors
  OPCUA --> VALIDATE
  BACNET --> VALIDATE
  HIST --> VALIDATE
  MES --> VALIDATE
  CMMS --> VALIDATE
  ERP --> VALIDATE
  QMS --> VALIDATE
  SCHED --> VALIDATE
  DOCS --> VALIDATE

  VALIDATE --> BUS
  VALIDATE --> SCHEMA

  %% Event/data flow
  BUS --> EVENT_SVC
  BUS --> OPDB
  BUS --> TSDB
  BUS --> GRAPH
  DOCS --> OBJECTS
  DOCS --> VECTOR

  OPDB --> API_GW
  TSDB --> EVENT_SVC
  GRAPH --> ASSET
  VECTOR --> KNOW
  OBJECTS --> KNOW
  AUDIT_STORE --> AUDIT

  %% Product outputs
  PSVC --> OUTPUTS
  MMSVC --> OUTPUTS
  CASVC --> OUTPUTS
  MISVC --> OUTPUTS
  PRSVC --> OUTPUTS
  FILSVC --> OUTPUTS

  OUTPUTS --> UI
  OUTPUTS --> APPROVAL_Q
  APPROVAL_Q --> APPROVAL
  APPROVAL --> ACTION_ROUTER

  ACTION_ROUTER --> CMMS
  ACTION_ROUTER --> QMS
  ACTION_ROUTER --> MES
  ACTION_ROUTER --> ERP
  ACTION_ROUTER --> SCHED
  ACTION_ROUTER --> REPORTS
  ACTION_ROUTER --> NOTIFY

  REPORTS --> UI
  NOTIFY --> UI
  AUDIT_UI --> AUDIT

  %% Audit events
  PSVC -.-> BUS
  MMSVC -.-> BUS
  CASVC -.-> BUS
  MISVC -.-> BUS
  PRSVC -.-> BUS
  FILSVC -.-> BUS
  TEMPORAL -.-> BUS
  AGENTS -.-> BUS
  MODEL_GW -.-> BUS
  APPROVAL -.-> BUS
  ACTION_ROUTER -.-> BUS
  API_GW -.-> BUS

  BUS --> AUDIT
  AUDIT --> AUDIT_STORE
```

## Connector Safety Boundary

Production-oriented protocol connector work for OPC-UA, MQTT, and BACnet is
read-only by default. Connection profiles describe configured sources that the
platform may test or read; they are not command definitions and they must not
create a PLC, DCS, SCADA, QMS, MES, or product-disposition write path.

Connector output must pass through the ingestion layer and the normalized
`FactoryEvent` contract before Process Sentinel, evidence timelines,
recommendations, RCA/CAPA drafts, or Workbench views consume it. The operator
console may show connection health, mapping state, source inventory, and
redacted diagnostics, but those screens remain read-only.

Local Demo-Factory endpoints are development and test fixtures only. They are
external local protocol sources for connector diagnostics; they are not
production dependencies and do not prove production readiness. See
`docs/CONNECTOR_SAFETY_MODEL.md` for the protocol profile
assumptions, local fixture endpoints, and forbidden writeback classes.

## Future AI Architecture

Post-MVP AI capabilities should extend the Factory Intelligence Layer without
changing the first Process Sentinel slice. The AI architecture should be
local-first, model-agnostic, and governed:

- Platform services and agents call a Local Model Gateway instead of calling
  individual model providers directly.
- The gateway can support local and remote-compatible providers such as Ollama,
  llama.cpp, vLLM, and OpenAI-compatible endpoints.
- A Model Router should prefer small specialized local models for routine tasks
  and use larger local or external LLMs only for complex reasoning,
  summarization, or fallback cases.
- RAG indexes and Factory Memory provide site-specific context with cited
  evidence before any fine-tuning work.
- A Site AI Package captures site profile, hierarchy, tag mappings, document
  corpus, RAG indexes, training/evaluation datasets, prompt templates, adapter
  metadata, routing config, tool registry config, validation artifacts, and a
  deployment manifest.
- Model, prompt, tool, dataset, and evaluation registries provide auditability,
  version tracking, approval history, and rollback support.
- AI outputs remain human-reviewed decision support and must flow through
  governed recommendation and approval workflows.

## Core Architectural Layers

### 1. Source Layer

The source layer represents systems that produce data:

- External Demo-Factory protocol services
- MQTT brokers
- OPC UA servers
- MES APIs
- QMS APIs
- Historian APIs
- CSV uploads
- Manual notes

The current runtime direction starts with external Demo-Factory fixtures and
read-only protocol adapters.

### 2. Ingestion Layer

The ingestion layer converts raw source data into candidate platform events.

Responsibilities:

- Read source data
- Apply source-specific mapping
- Validate required fields
- Attach source metadata
- Reject malformed messages
- Emit normalized events

### 3. Unified Factory Event Layer

The unified factory event model is the platform's central contract.

All services should exchange operational data using documented event schemas.

Core event categories:

- Asset telemetry event
- Process measurement event
- Quality measurement event
- Work order event
- Material event
- Deviation event
- Recommendation event
- Approval event
- Audit event

### 4. Storage Layer

The MVP can use PostgreSQL with schema patterns that support:

- Relational context
- Time-series measurements
- Event history
- Recommendation state
- Approval state
- Audit history

Do not prematurely optimize with too many databases.

### 5. Intelligence Layer

The intelligence layer interprets factory state.

MVP intelligence should be simple and explainable:

- Rolling averages
- Control limits
- Threshold rules
- Drift indicators
- Correlation windows
- Evidence scoring

Avoid opaque ML until the deterministic workflow is working.

### 6. Evidence Layer

The evidence layer explains why the system believes something matters.

Evidence should include:

- Signal names
- Values
- Time windows
- Baselines
- Deviations from baseline
- Related work orders
- Related quality results
- Related assets/materials
- Similar prior incidents when available

### 7. Governed Action Layer

The governed action layer converts detections into recommendations that humans can approve, reject, or defer.

This layer must never silently perform high-impact action.

Recommendation states:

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

### 8. API Layer

The API layer exposes platform capabilities to the UI and future integrations.

MVP API groups:

- `/health`
- `/events`
- `/assets`
- `/work-orders`
- `/quality`
- `/sentinel/detections`
- `/sentinel/evidence`
- `/recommendations`
- `/approvals`
- `/reports`

### 9. Application Layer

The MVP UI should provide:

- Factory overview
- Active detections
- Evidence timeline
- Recommendation review
- Approval/rejection workflow
- RCA/CAPA draft view
- Learning log / incident memory

## Process Sentinel Flow

```mermaid
sequenceDiagram
    participant Sim as Factory Simulator
    participant Ing as Ingestion Worker
    participant Store as Event Store
    participant Sen as Process Sentinel
    participant Ev as Evidence Service
    participant Gov as Governed Actions
    participant UI as Web Workbench
    participant User as Quality Engineer

    Sim->>Ing: Emit process + quality events
    Ing->>Store: Write normalized factory events
    Sen->>Store: Query recent process windows
    Sen->>Sen: Detect drift
    Sen->>Ev: Request evidence timeline
    Ev->>Store: Fetch related events
    Ev->>Gov: Create recommendation with evidence
    Gov->>UI: Show review item
    User->>UI: Approve / reject / defer
    UI->>Gov: Record decision
    Gov->>Store: Write audit event
```

## MVP Service Boundaries

### `services/simulator`

Legacy local fixture code retained for existing tests and compatibility checks.
It is not the default FIP runtime source.

### `services/ingestion`

Receives data and normalizes events.

Should support:

- Simulator ingestion
- Event validation
- Error handling
- Dead-letter style logging
- Contract tests

### `services/api`

Serves UI and integration endpoints.

Should support:

- Health check
- Event query
- Detection query
- Evidence query
- Recommendation review
- Report draft endpoints

### `services/process-sentinel`

Detects process and quality drift.

Should support:

- Deterministic rule engine
- Configurable thresholds
- Evidence window construction
- Recommendation creation
- Unit tests for every rule

### `apps/web`

Provides user-facing workbench.

Should support:

- Dashboard
- Detection list
- Evidence timeline
- Recommendation approval workflow
- RCA/CAPA draft preview

### `packages/factory-events`

Shared event schemas and fixtures.

Should support:

- Schema definitions
- Validators
- Sample events
- Contract tests

## Data Flow Rules

1. Raw source data must not flow directly to UI.
2. Services should use normalized event contracts.
3. Recommendations must cite evidence.
4. Approvals must create audit events.
5. Simulator data must be clearly labeled.
6. Every external input must be validated.

## Suggested Domain Model

```mermaid
erDiagram
    SITE ||--o{ AREA : contains
    AREA ||--o{ LINE : contains
    LINE ||--o{ ASSET : contains
    ASSET ||--o{ PROCESS_MEASUREMENT : emits
    WORK_ORDER ||--o{ PROCESS_MEASUREMENT : contextualizes
    WORK_ORDER ||--o{ QUALITY_MEASUREMENT : produces
    MATERIAL_LOT ||--o{ WORK_ORDER : consumed_by
    PROCESS_MEASUREMENT ||--o{ DETECTION : contributes_to
    QUALITY_MEASUREMENT ||--o{ DETECTION : contributes_to
    DETECTION ||--o{ EVIDENCE_ITEM : supported_by
    DETECTION ||--o{ RECOMMENDATION : generates
    RECOMMENDATION ||--o{ APPROVAL_DECISION : reviewed_by
    APPROVAL_DECISION ||--o{ AUDIT_EVENT : records
```

## Deployment Architecture For Local Development

```mermaid
flowchart LR
    Dev["Developer Machine"] --> Compose["Docker Compose"]
    Compose --> Web["Next.js Web"]
    Compose --> API["FastAPI API"]
    Compose --> Worker["Ingestion Worker"]
    Compose --> Simulator["Factory Simulator"]
    Compose --> DB["PostgreSQL"]
    Compose --> Broker["MQTT Broker"]
```

## Production Direction

Production deployment is out of scope for the first MVP, but the architecture should not block it.

Future deployment should support:

- Containerized services
- Environment-specific config
- Secrets management
- Observability
- Role-based access
- Tenant isolation
- Connector isolation
- Audit retention
- Safe action dispatch policies

## Architecture Decision Records

Use `docs/decisions/` for major decisions.

Create an ADR when changing:

- Primary language/framework
- Service boundaries
- Storage design
- Event schema
- Governance model
- Test strategy
- Deployment model
- Security model
