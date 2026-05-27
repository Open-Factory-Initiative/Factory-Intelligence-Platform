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

- Connections: define redacted OPC-UA, MQTT, and BACnet profiles.
- Protocol Diagnostics: test configured profiles with read-only checks.
- Tag/Source Browser: inspect source inventory, mapping state, quality, asset,
  area, and FactoryEvent context.
- Sentinel pages: show detections, evidence, governed recommendations, and
  RCA/CAPA draft previews.

## Scope Rejections

Do not add production enterprise IA, auth/RBAC administration, arbitrary tag
writes, equipment control, product disposition, QMS/MES writeback, production
CAPA creation, electronic signatures, or production validation claims as part
of this runtime IA.
