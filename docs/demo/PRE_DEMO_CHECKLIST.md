# Runtime Pre-Check

Use this checklist for the Docker/Demo-Factory runtime direction.

- [ ] Demo-Factory is available as a separate sibling checkout.
- [ ] Demo-Factory protocol services can be started with Docker Compose.
- [ ] FIP is on a branch for one issue only.
- [ ] FIP local dependencies are installed.
- [ ] The API health endpoint can be checked with `curl http://localhost:8000/health`
  when the runtime stack is available.
- [ ] Connector profiles use references for secrets and certificates.
- [ ] The Workbench shows read-only diagnostics and does not expose writeback
  actions.
- [ ] Presenter language says local development fixture, read-only connectors,
  advisory findings, and human-reviewed recommendations.
- [ ] Presenter language does not claim production readiness, validated GxP use,
  industrial writeback, product disposition, or QMS/MES writeback.
