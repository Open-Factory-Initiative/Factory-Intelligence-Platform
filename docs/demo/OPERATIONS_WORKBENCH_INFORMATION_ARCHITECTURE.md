# Operations Workbench Runtime Information Architecture

## Purpose

This document replaces the old generated-data demo IA. The Workbench should
support the Docker/Demo-Factory runtime direction while keeping the existing
Sentinel workflows usable.

## Runtime Navigation

- Overview
- Connections
- Protocol Diagnostics
- Tag/Source Browser
- Process Sentinel
- Detections
- Recommendations
- RCA/CAPA Draft

## Runtime Data Path

```text
External Demo-Factory protocol sources
-> read-only connector profiles and adapters
-> FactoryEvent ingestion and storage
-> Process Sentinel
-> API
-> Workbench
```

## Page Boundaries

- Overview: global factory context, runtime health, summary metrics, and
  deterministic context Q&A over current browser-safe API data.
- Connections: define redacted OPC-UA, MQTT, and BACnet profiles.
- Protocol Diagnostics: test configured profiles with read-only checks.
- Tag/Source Browser: inspect source inventory, mapping state, quality, asset,
  area, and FactoryEvent context.
- `/process-sentinel`: workflow entry point for Process Sentinel.
- Sentinel pages: show detections, evidence, governed recommendations, and
  RCA/CAPA draft previews. Overview is global factory context and is not a
  Process Sentinel workflow step.

## Context Questions

The overview dashboard can post deterministic questions to
`POST /context/questions`. V1 answers only from existing FIP API data: current
site, area, asset, batch, work order, product, detection count, primary
detection evidence, recommendation status, API health, and connection profile
summaries.

Unsupported questions must fail safely with `confidence: "unsupported"` and
suggested example questions. Do not add an LLM, AI SDK, model gateway, RAG
index, external provider, secret exposure, production-readiness claim, or
writeback behavior to this IA.

## Scope Rejections

Do not add production enterprise IA, auth/RBAC administration, arbitrary tag
writes, equipment control, product disposition, QMS/MES writeback, production
CAPA creation, electronic signatures, or production validation claims as part
of this runtime IA.
