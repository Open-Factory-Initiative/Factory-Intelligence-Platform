# Demo-Factory OPC-UA Fixture Notes

## Status

The OPC-UA namespace for local source simulation belongs in Demo-Factory. FIP
uses configured connection profiles and read-only adapters to consume external
OPC-UA sources.

## FIP Expectations

- OPC-UA source access is configured through `ProtocolConnectionProfile`.
- `opcua.node_ids` is the allowed read list.
- Credentials and certificates are referenced and redacted in browser-facing
  responses.
- Readings are normalized into FactoryEvents before Process Sentinel consumes
  them.
- FIP does not browse arbitrary namespaces as a production claim.
- FIP does not write OPC-UA nodes.

## Local Fixture Endpoint

Use local endpoints only as development fixtures, for example:

```text
opc.tcp://localhost:4840/ofi/demo
```

This endpoint is not a production dependency or validation artifact.
