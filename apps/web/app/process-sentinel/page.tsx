import Link from "next/link";

import {
  ApiErrorPanel,
  EmptyState,
  StatusBadge,
} from "../components/demo-state";
import {
  type Detection,
  type Equipment,
  type EvidenceItem,
  type Recommendation,
  formatApiError,
  workbenchApi,
} from "../../lib/api-client";

export const dynamic = "force-dynamic";

export default async function ProcessSentinelPage() {
  const result = await loadProcessSentinelWorkbench();

  return (
    <section className="sentinel-console">
      <header className="sentinel-commandbar">
        <div>
          <h1>Process Sentinel</h1>
        </div>
        <div className="sentinel-commandbar-actions" aria-label="Process Sentinel actions">
          <button className="toolbar-button" type="button">
            Last 8 hours
          </button>
          <button className="toolbar-button" type="button">
            Filters
          </button>
          <Link className="toolbar-button toolbar-button-primary" href="/connections">
            Configure Connections
          </Link>
        </div>
      </header>

      <div className="sentinel-search-row">
        <label className="sentinel-search-field">
          <span className="sr-only">Ask about current factory context</span>
          <input
            placeholder="Ask about current factory context..."
            readOnly
            type="search"
          />
        </label>
        <Link className="sentinel-tune-link" href="/protocol-diagnostics">
          Source Health
        </Link>
      </div>

      <section className="sentinel-stage-strip" aria-label="Process Sentinel workflow stage">
        <article className="active">
          <strong>1</strong>
          <span>Detect</span>
          <small>{result.ok ? `${result.newCount} new` : "Unavailable"}</small>
        </article>
        <article>
          <strong>2</strong>
          <span>Explain</span>
          <small>{result.ok ? `${result.explainCount} explained` : "Unavailable"}</small>
        </article>
        <article>
          <strong>3</strong>
          <span>Review</span>
          <small>{result.ok ? `${result.reviewCount} pending` : "Unavailable"}</small>
        </article>
        <article>
          <strong>4</strong>
          <span>Draft</span>
          <small>{result.ok ? `${result.draftCount} in progress` : "Unavailable"}</small>
        </article>
      </section>

      {!result.ok ? <ApiErrorPanel message={result.message} /> : null}

      {result.ok && result.detections.length === 0 ? (
        <EmptyState
          nextStep="Configure a read-only connection, verify source health, then refresh this page after Process Sentinel stores cases."
          text="No Process Sentinel cases are available for the current operational state yet."
          title="No detections returned"
        />
      ) : null}

      {result.ok && result.selectedDetection ? (
        <div className="sentinel-workbench-grid">
          <section className="sentinel-queue-card" aria-label="Detection queue">
            <div className="sentinel-card-heading">
              <h2>Detection Queue ({result.detections.length})</h2>
              <label>
                <span>View</span>
                <select defaultValue="all-open">
                  <option value="all-open">All Open</option>
                  <option value="review">Review</option>
                  <option value="explain">Explain</option>
                </select>
              </label>
            </div>
            <div className="sentinel-table-wrap">
              <table className="sentinel-table">
                <thead>
                  <tr>
                    <th>Severity</th>
                    <th>Detection Title</th>
                    <th>Unit</th>
                    <th>Detected At</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {result.detections.map((detection) => {
                    const isSelected =
                      detection.detection_id === result.selectedDetection?.detection_id;

                    return (
                      <tr
                        className={isSelected ? "selected" : undefined}
                        key={detection.detection_id}
                      >
                        <td>
                          <StatusBadge
                            tone={severityTone(detection.severity)}
                            value={detection.severity}
                          />
                        </td>
                        <td>
                          <Link href={`/detections/${detection.detection_id}`}>
                            {detection.summary}
                          </Link>
                        </td>
                        <td>{formatAssetLabel(detection, result.equipmentById)}</td>
                        <td>{formatClock(detection.created_at)}</td>
                        <td>
                          <span className="sentinel-status-dot" aria-hidden="true" />
                          {formatStatus(detection.status)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="sentinel-pagination">
              <span>1-{result.detections.length} of {result.detections.length}</span>
              <span>Rows per page 10</span>
            </div>
          </section>

          <section className="sentinel-detail-stack">
            <article className="sentinel-finding-card">
              <div className="sentinel-finding-header">
                <div>
                  <span className="status-label">Selected Finding</span>
                  <h2>{result.selectedDetection.summary}</h2>
                </div>
                <StatusBadge
                  tone={severityTone(result.selectedDetection.severity)}
                  value={result.selectedDetection.severity}
                />
              </div>
              <dl className="sentinel-finding-meta">
                <div>
                  <dt>Unit</dt>
                  <dd>{formatAssetLabel(result.selectedDetection, result.equipmentById)}</dd>
                </div>
                <div>
                  <dt>Detected At</dt>
                  <dd>{formatDateTime(result.selectedDetection.created_at)}</dd>
                </div>
                <div>
                  <dt>Duration</dt>
                  <dd>{formatDuration(result.selectedDetection)}</dd>
                </div>
                <div>
                  <dt>Status</dt>
                  <dd>{formatStatus(result.selectedDetection.status)}</dd>
                </div>
                <div>
                  <dt>Owner</dt>
                  <dd>Unassigned</dd>
                </div>
              </dl>
              <p>
                {result.selectedDetection.summary} Confidence is{" "}
                {Math.round(result.selectedDetection.confidence * 100)}% for the
                current operating window.
              </p>
              <nav className="sentinel-tabs" aria-label="Finding detail tabs">
                <span className="active">Evidence</span>
                <span>Signals</span>
                <span>KPIs</span>
                <span>Context</span>
                <span>Notes (0)</span>
                <span>Linked Items ({result.selectedRecommendation ? 1 : 0})</span>
              </nav>
              <section className="sentinel-evidence-panel">
                <div className="sentinel-card-heading">
                  <h3>Evidence Timeline</h3>
                  <Link className="toolbar-button" href={`/detections/${result.selectedDetection.detection_id}`}>
                    Open Trend
                  </Link>
                </div>
                {result.evidence.length > 0 ? (
                  <table className="sentinel-evidence-table">
                    <thead>
                      <tr>
                        <th>Time</th>
                        <th>Evidence</th>
                        <th>Score</th>
                        <th>Severity</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.evidence.map((item) => (
                        <tr key={item.evidence_id}>
                          <td>{formatClock(item.timestamp)}</td>
                          <td>
                            <strong>{item.title}</strong>
                            <span>{item.description}</span>
                          </td>
                          <td>{Math.round(item.score * 100)}%</td>
                          <td>
                            <StatusBadge tone={severityTone(item.severity)} value={item.severity} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p>No evidence items are linked to this finding yet.</p>
                )}
              </section>
            </article>

            <article className="sentinel-recommendation-card">
              <div className="sentinel-finding-header">
                <div>
                  <span className="status-label">Governed Recommendation</span>
                  <h2>{result.selectedRecommendation ? "Recommendation Draft" : "No recommendation linked"}</h2>
                </div>
                <StatusBadge tone="warning" value="Human Review Required" />
              </div>
              {result.selectedRecommendation ? (
                <div className="sentinel-recommendation-grid">
                  <section>
                    <h3>Recommendation</h3>
                    <p>{result.selectedRecommendation.recommended_action}</p>
                    <h3>Expected Outcome</h3>
                    <p>
                      Reduce quality risk while the affected work order is under
                      human review.
                    </p>
                  </section>
                  <section>
                    <h3>Rationale</h3>
                    <p>{result.selectedRecommendation.rationale}</p>
                    <h3>Reference Evidence</h3>
                    <p>{result.selectedRecommendation.evidence_ids.join(", ")}</p>
                  </section>
                </div>
              ) : (
                <p>No governed recommendation has been generated for this case yet.</p>
              )}
              <div className="sentinel-action-row">
                <Link
                  className="primary-action"
                  href={`/recommendations?detection_id=${result.selectedDetection.detection_id}`}
                >
                  Review & Edit
                </Link>
                <Link className="secondary-action" href="/tag-source-browser">
                  Request More Analysis
                </Link>
                <Link className="secondary-action" href="/connections">
                  Configure Connections
                </Link>
              </div>
            </article>
          </section>
        </div>
      ) : null}
    </section>
  );
}

async function loadProcessSentinelWorkbench() {
  try {
    const [detections, recommendations, equipment] = await Promise.all([
      workbenchApi.listDetections(),
      workbenchApi.listRecommendations(),
      workbenchApi.listEquipment(),
    ]);
    const selectedDetection = selectDetection(detections);
    const evidence = selectedDetection
      ? await workbenchApi.listDetectionEvidence(selectedDetection.detection_id)
      : [];
    const selectedRecommendation = selectedDetection
      ? recommendations.find(
          (recommendation) =>
            recommendation.detection_id === selectedDetection.detection_id,
        ) ?? null
      : null;

    return {
      detections,
      draftCount: recommendations.filter((item) => item.status === "draft").length,
      equipmentById: new Map(equipment.map((item) => [item.equipment_id, item])),
      evidence,
      explainCount: detections.filter((item) => item.status === "investigating").length,
      newCount: detections.filter((item) => item.status === "new").length,
      ok: true as const,
      reviewCount: recommendations.filter((item) => item.status === "needs_review").length,
      selectedDetection,
      selectedRecommendation,
    };
  } catch (error) {
    return { message: formatApiError(error), ok: false as const };
  }
}

function selectDetection(detections: Detection[]): Detection | null {
  return [...detections].sort((left, right) => {
    const severityDelta = severityRank(right.severity) - severityRank(left.severity);
    if (severityDelta !== 0) {
      return severityDelta;
    }
    return Date.parse(right.created_at) - Date.parse(left.created_at);
  })[0] ?? null;
}

function severityRank(severity: Detection["severity"] | EvidenceItem["severity"]) {
  if (severity === "high") {
    return 3;
  }
  if (severity === "medium") {
    return 2;
  }
  return 1;
}

function severityTone(severity: Detection["severity"] | EvidenceItem["severity"]) {
  if (severity === "high") {
    return "danger";
  }
  if (severity === "medium") {
    return "warning";
  }
  return "info";
}

function formatAssetLabel(
  detection: Detection,
  equipmentById: Map<string, Equipment>,
): string {
  const assetId = detection.related_asset_ids[0];
  return assetId ? equipmentById.get(assetId)?.name ?? assetId : "Unassigned";
}

function formatStatus(status: Detection["status"]): string {
  if (status === "recommendation_created") {
    return "Review";
  }
  if (status === "investigating") {
    return "Explain";
  }
  return status.replaceAll("_", " ");
}

function formatClock(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    hour: "2-digit",
    hour12: false,
    minute: "2-digit",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatDuration(detection: Detection): string {
  const start = Date.parse(detection.time_window_start);
  const end = Date.parse(detection.time_window_end);
  if (Number.isNaN(start) || Number.isNaN(end) || end <= start) {
    return "Current window";
  }
  return `${Math.round((end - start) / 60_000)} min`;
}
