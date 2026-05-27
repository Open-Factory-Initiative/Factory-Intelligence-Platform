# Demo-Factory Connection Profiles

These fixtures describe read-only local connection profiles for the separate
Demo-Factory Docker Compose stack. They are safe development fixtures, not real
plant configuration.

Use `connection_profiles.json` when mounting or pointing the FIP API at a
complete profile store. The individual protocol files are easier to review and
are used by contract tests.

The Docker-to-host defaults use `host.docker.internal`:

- OPC-UA: `opc.tcp://host.docker.internal:4840/freeopcua/server/`
- MQTT: `mqtt://host.docker.internal:1883`
- BACnet: `host.docker.internal:47808`

The `mapping_reference` values intentionally point at unmapped/default fixture
references. Source-to-FactoryEvent mapping is expanded in a later issue.

These fixtures must stay read-only. Do not add raw credentials, customer data,
production endpoints, command topics, BACnet commandable-property writes, or
QMS/MES writeback configuration.
