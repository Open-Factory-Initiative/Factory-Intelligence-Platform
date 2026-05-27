# Operations Workbench Runtime Notes

## Status

This document replaces the old Workbench runbook for the in-repo generated-data
demo. The Workbench is moving toward the Dockerized FIP runtime where external
Demo-Factory protocol services provide local source data.

## Current Direction

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Start Demo-Factory separately:

```bash
cd ../Demo-Factory
docker compose up -d --build
```

Start FIP:

```bash
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
```

For focused Workbench development before all Compose services land:

```bash
make api
cd apps/web
npm run dev
```

## Safety Language

Use these phrases:

- read-only connector diagnostics
- external Demo-Factory protocol data
- local development fixture
- advisory Process Sentinel finding
- human-reviewed decision support
- governed recommendation

Do not claim production readiness, validated GxP use, electronic signatures,
industrial writeback, product disposition, or QMS/MES writeback.
