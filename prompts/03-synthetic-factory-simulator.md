# Prompt 03: External Source Runtime Fixtures

Act as a senior manufacturing software engineer building a read-only factory
intelligence runtime.

Goal: define the next narrow slice for consuming external Demo-Factory protocol
data through FIP connectors.

Runtime direction:

```text
Demo-Factory protocols
-> FIP read-only connector worker
-> FactoryEvent ingestion and storage
-> Process Sentinel worker
-> FastAPI API
-> Next.js Workbench
```

Requirements:

- Do not build or extend an in-repo source simulator as the default path.
- Treat Demo-Factory as a separate local source/simulation repository.
- Keep connector behavior read-only.
- Use existing `ProtocolConnectionProfile` and `FactoryEvent` contracts.
- Document fixture endpoints and environment assumptions.
- Add tests for redaction, source normalization, and safety boundaries.
- Update `docs/LEARNING_LOG.md`.

Do not implement industrial writeback, arbitrary tag writes, product
disposition, QMS/MES writeback, production validation, or cloud deployment in
this prompt.
