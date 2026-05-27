import Link from "next/link";

export const dynamic = "force-dynamic";

export default function ProcessSentinelPage() {
  return (
    <section className="content-panel">
      <div>
        <h1>Process Sentinel</h1>
        <p className="lead">
          Follow the read-only Process Sentinel workflow from detection, to
          evidence explanation, to governed recommendation review, to RCA/CAPA
          draft preview.
        </p>
      </div>
      <div className="decision-note">
        Process Sentinel is advisory decision support over the current
        operational event store. It is read-only and does not perform external
        execution, product disposition, QMS/MES updates, or production CAPA
        creation.
      </div>
      <section className="workflow-links" aria-label="Process Sentinel workflow">
        <article className="data-card compact">
          <span className="status-label">Detect</span>
          <h2>Detections</h2>
          <p>Review active Process Sentinel findings and open the primary evidence path.</p>
          <Link className="secondary-action" href="/detections">
            Open detections
          </Link>
        </article>
        <article className="data-card compact">
          <span className="status-label">Review</span>
          <h2>Recommendations</h2>
          <p>Record a human approval, rejection, or deferral for advisory recommendations.</p>
          <Link className="secondary-action" href="/recommendations">
            Open recommendations
          </Link>
        </article>
        <article className="data-card compact">
          <span className="status-label">Draft</span>
          <h2>RCA/CAPA Draft</h2>
          <p>Preview investigation draft language generated from current Sentinel state.</p>
          <Link className="secondary-action" href="/rca-capa-draft">
            Open RCA/CAPA draft
          </Link>
        </article>
      </section>
    </section>
  );
}
