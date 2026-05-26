import { LoadingState } from "../components/demo-state";

export default function TagSourceBrowserLoading() {
  return (
    <section className="protocol-operations-page loading-panel">
      <header className="page-heading">
        <div>
          <span className="status-label">Protocol Operations</span>
          <h1>Tag/Source Browser</h1>
        </div>
      </header>
      <LoadingState title="Loading source browser" />
    </section>
  );
}
