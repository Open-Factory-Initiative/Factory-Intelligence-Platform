# Security Model

## MVP Security Posture

The MVP is local-development-first and external-source-first through
Demo-Factory fixtures and read-only connectors. It should not be connected to
real industrial control systems by default.

## Security Principles

- No secrets in git
- Validate all external input
- Use least privilege
- Separate recommendations from actions
- Audit human decisions
- Make local fixture behavior explicit
- Do not build unsafe industrial writeback paths

## Secrets

Use `.env.example` to document required variables.

Never commit:

- API keys
- Plant credentials
- Customer data
- Historian credentials
- QMS/MES/ERP credentials
- Production connection strings

## Industrial Safety

The MVP must not:

- Write to real PLCs
- Write to real SCADA/DCS
- Change machine parameters
- Perform arbitrary tag writes
- Release product
- Quarantine product
- Perform product disposition
- Close deviations
- Write to QMS/MES records
- Create production CAPA records

Future production integrations must use explicit approval, policy checks, and audit trails.

## Connector Security Boundary

Protocol connection management for OPC-UA, MQTT, and BACnet is read-only by
default. Connection profiles may reference endpoints, configured sources, and
secret or certificate references, but browser-facing responses must redact raw
secret material, private keys, certificate bodies, tokens, and production
connection strings.

Read-only diagnostics may verify reachability and configured source access.
They must not publish MQTT commands, write OPC-UA nodes, write BACnet
properties, change machine parameters, disposition product, or write to QMS/MES.

Local Demo-Factory endpoints are development/test fixtures, not production
dependencies or validation evidence. The full connector safety model, protocol
profile assumptions, and local fixture endpoints are documented in
`docs/CONNECTOR_SAFETY_MODEL.md`.

## Local AI Data Boundaries

Future model-enabled workflows should be local-first and site-aware. Local model
deployment is preferred for site-specific data, and remote-compatible model
providers must be explicitly configured, approved, and audited before use.

- No unapproved site data should leave the site boundary.
- RAG corpora, training datasets, prompts, model adapters, and evaluation
  records should be traceable to approved sources.
- Model outputs remain advisory and must not trigger factory-state changes
  outside governed review workflows.
- Tool access for agents should be registered, permissioned, and logged.

## Dependency Security

Before adding dependencies:

- Check license
- Check maintenance status
- Check known security issues
- Prefer mature packages
- Avoid unnecessary packages
