export default function ProtocolDiagnosticsLoading() {
  return (
    <section className="protocol-operations-page loading-panel" aria-busy="true">
      <span className="status-label">Protocol Operations</span>
      <h1>Protocol Diagnostics</h1>
      <p className="lead">
        Loading read-only protocol diagnostics from the Factory Intelligence API.
      </p>
    </section>
  );
}
