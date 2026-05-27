# Simulator Service Status

`services/simulator` is no longer the default Factory Intelligence Platform
runtime source.

The current runtime direction is:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Demo-Factory is the separate local source/simulation repository. Keep the code
in this directory available for legacy tests, historical fixtures, and narrowly
scoped compatibility checks, but do not present it as the default FIP
development or demo path.

For current runtime instructions, use `docs/runtime/DOCKER_COMPOSE.md`,
`docs/runtime/TROUBLESHOOTING.md`, and `docs/DEMO_RUNBOOK.md`.

Safety boundary: FIP remains read-only by default. This legacy fixture is not a
production OPC-UA connector, and FIP must not perform industrial writeback,
arbitrary tag writes, product disposition, or QMS/MES writeback.
