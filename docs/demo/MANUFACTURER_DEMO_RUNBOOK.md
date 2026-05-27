# Manufacturer Runtime Discussion Guide

## Status

This document replaces the old manufacturer runbook for the in-repo
generated-data demo. FIP's current direction is to consume external Demo-Factory
protocol data through read-only connectors.

## Runtime Framing

Explain the demo direction this way:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvents
-> Process Sentinel
-> Evidence and governed recommendations
-> Operations Workbench
```

The discussion should focus on whether the evidence, source context, and
governed recommendation workflow match real investigation needs.

## Safety Boundary

FIP does not perform industrial writeback, arbitrary tag writes, equipment
control, product disposition, QMS/MES writeback, or production CAPA creation.
Local Docker and Demo-Factory validation is not a production-readiness,
validated-use, electronic-signature, or compliance claim.

## Related Docs

- `docs/DEMO_RUNBOOK.md`
- `docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md`
- `docs/demo/DEMO_SAFE_COPY_GUIDELINES.md`
- `docs/demo/TROUBLESHOOTING.md`
