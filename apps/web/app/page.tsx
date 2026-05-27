import Link from "next/link";

import { ApiErrorPanel, StatusBadge } from "./components/demo-state";
import { ContextQuestionPanel } from "./context-question-panel";
import {
  type Area,
  type Batch,
  type Detection,
  type Equipment,
  type ProcessSignal,
  type Recommendation,
  type Site,
  formatApiError,
  workbenchApi,
} from "../lib/api-client";
import { productCopy } from "../lib/product-copy";

export const dynamic = "force-dynamic";

const activeDetectionStatuses = new Set<Detection["status"]>([
  "new",
  "investigating",
  "recommendation_created",
  "acknowledged",
]);

const pendingRecommendationStatuses = new Set<Recommendation["status"]>([
  "draft",
  "proposed",
  "needs_review",
]);

export default async function OverviewPage() {
  const overview = await loadOverview();

  return (
    <section className="overview-dashboard">
      <header className="overview-commandbar">
        <div>
          <span className="status-label">Operations Overview</span>
          <h1>{overview.ok ? overview.context.siteName : productCopy.siteName}</h1>
          <p>{overview.ok ? overview.context.siteDescription : productCopy.siteSubtitle}</p>
        </div>
        <div className="overview-commandbar-actions">
          <Link className="toolbar-button" href="/connections">
            Configure Connections
          </Link>
          <Link className="toolbar-button toolbar-button-primary" href="/process-sentinel">
            Open Process Sentinel
          </Link>
        </div>
      </header>

      <ContextQuestionPanel />

      {!overview.ok ? <ApiErrorPanel message={overview.message} /> : null}

      {overview.ok ? (
        <>
          <section className="overview-summary-row" aria-label="Current operational state">
            <article>
              <span className="status-label">Active Cases</span>
              <strong>{overview.activeDetections.length}</strong>
              <small>Process Sentinel</small>
            </article>
            <article>
              <span className="status-label">Pending Reviews</span>
              <strong>{overview.pendingRecommendations.length}</strong>
              <small>Human disposition</small>
            </article>
            <article>
              <span className="status-label">Data Health</span>
              <strong>{overview.dataHealthLabel}</strong>
              <small>{productCopy.dataSourceLabel}</small>
            </article>
            <article>
              <span className="status-label">Last Updated</span>
              <strong>{overview.context.lastUpdated}</strong>
              <small>Current session</small>
            </article>
          </section>

          <section className="overview-main-grid" aria-label="Factory operations dashboard">
            <article className="factory-context-card">
              <div className="section-heading">
                <div>
                  <span className="status-label">Factory Context</span>
                  <h2>Connected operational graph</h2>
                </div>
                <Link className="secondary-action compact-action" href="/tag-source-browser">
                  Browse sources
                </Link>
              </div>
              <FactoryContextGraph context={overview.context} />
            </article>

            <article className="priority-case-card">
              <span className="status-label">Priority Case</span>
              {overview.importantDetection ? (
                <>
                  <h2>{overview.importantDetection.summary}</h2>
                  <dl className="compact-detail-list">
                    <div>
                      <dt>Severity</dt>
                      <dd>
                        <StatusBadge
                          tone={severityTone(overview.importantDetection.severity)}
                          value={overview.importantDetection.severity}
                        />
                      </dd>
                    </div>
                    <div>
                      <dt>Status</dt>
                      <dd>
                        <StatusBadge
                          tone={detectionStatusTone(overview.importantDetection.status)}
                          value={overview.importantDetection.status}
                        />
                      </dd>
                    </div>
                    <div>
                      <dt>Confidence</dt>
                      <dd>{Math.round(overview.importantDetection.confidence * 100)}%</dd>
                    </div>
                    <div>
                      <dt>Work order</dt>
                      <dd>{overview.context.workOrderId}</dd>
                    </div>
                  </dl>
                  <div className="overview-action-row">
                    <Link
                      className="primary-action"
                      href={`/detections/${overview.importantDetection.detection_id}`}
                    >
                      Review case
                    </Link>
                    <Link
                      className="secondary-action"
                      href={`/recommendations?detection_id=${overview.importantDetection.detection_id}`}
                    >
                      Review recommendation
                    </Link>
                  </div>
                </>
              ) : (
                <>
                  <h2>No active cases</h2>
                  <p>No active Process Sentinel cases are available in the current operational state.</p>
                  <Link className="secondary-action" href="/process-sentinel">
                    Open Process Sentinel
                  </Link>
                </>
              )}
            </article>

            <article className="overview-side-card">
              <span className="status-label">Operational Context</span>
              <h2>{overview.context.areaName}</h2>
              <dl className="compact-detail-list">
                <div>
                  <dt>Line</dt>
                  <dd>{overview.context.lineDescription}</dd>
                </div>
                <div>
                  <dt>Asset</dt>
                  <dd>{overview.context.assetName}</dd>
                </div>
                <div>
                  <dt>Signal</dt>
                  <dd>{overview.context.signalName}</dd>
                </div>
                <div>
                  <dt>Product</dt>
                  <dd>{overview.context.productName}</dd>
                </div>
              </dl>
            </article>

            <article className="overview-side-card">
              <span className="status-label">Integration & Governance</span>
              <dl className="compact-detail-list">
                <div>
                  <dt>Data source</dt>
                  <dd>{productCopy.dataSourceLabel}</dd>
                </div>
                <div>
                  <dt>Status</dt>
                  <dd>{productCopy.integrationStatusLabel}</dd>
                </div>
                <div>
                  <dt>Writeback policy</dt>
                  <dd>{productCopy.writebackPolicyLabel}</dd>
                </div>
                <div>
                  <dt>External submission</dt>
                  <dd>Not configured</dd>
                </div>
              </dl>
            </article>
          </section>
        </>
      ) : null}
    </section>
  );
}

function FactoryContextGraph({ context }: { context: OverviewContext }) {
  const nodes = [
    { className: "site", label: context.siteName, type: "Site" },
    { className: "area", label: context.areaName, type: "Area" },
    { className: "asset", label: context.assetName, type: "Asset" },
    { className: "signal", label: context.signalName, type: "Signal" },
    { className: "case", label: "Priority case", type: "Process Sentinel" },
    { className: "work-order", label: context.workOrderId, type: "Work order" },
    { className: "recommendation", label: "Recommendation", type: "Governed review" },
    { className: "historian", label: "Historian", type: "Connection" },
    { className: "qms", label: "QMS / LIMS", type: "Quality" },
    { className: "mes", label: "MES", type: "Production" },
  ];

  return (
    <div className="factory-context-graph" role="img" aria-label="Factory context graph">
      <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">
        <line x1="48" y1="16" x2="38" y2="34" />
        <line x1="38" y1="34" x2="48" y2="52" />
        <line x1="48" y1="52" x2="60" y2="66" />
        <line x1="48" y1="52" x2="36" y2="70" />
        <line x1="60" y1="66" x2="71" y2="48" />
        <line x1="60" y1="66" x2="79" y2="76" />
        <line x1="48" y1="52" x2="22" y2="52" />
        <line x1="36" y1="70" x2="18" y2="78" />
        <line x1="71" y1="48" x2="86" y2="35" />
        <line x1="79" y1="76" x2="88" y2="86" />
      </svg>
      {nodes.map((node) => (
        <div className={`factory-graph-node ${node.className}`} key={node.className}>
          <span />
          <strong>{node.label}</strong>
          <small>{node.type}</small>
        </div>
      ))}
    </div>
  );
}

type OverviewContext = {
  areaName: string;
  assetName: string;
  lastUpdated: string;
  lineDescription: string;
  productName: string;
  signalName: string;
  siteDescription: string;
  siteName: string;
  workOrderId: string;
};

async function loadOverview() {
  try {
    const [
      health,
      sites,
      areas,
      equipment,
      processSignals,
      batches,
      detections,
      recommendations,
    ] = await Promise.all([
      workbenchApi.getHealth(),
      workbenchApi.listSites(),
      workbenchApi.listAreas(),
      workbenchApi.listEquipment(),
      workbenchApi.listProcessSignals(),
      workbenchApi.listBatches(),
      workbenchApi.listDetections(),
      workbenchApi.listRecommendations(),
    ]);
    const activeDetections = detections.filter((detection) =>
      activeDetectionStatuses.has(detection.status),
    );
    const pendingRecommendations = recommendations.filter((recommendation) =>
      pendingRecommendationStatuses.has(recommendation.status),
    );
    const importantDetection = selectImportantDetection(activeDetections);

    return {
      activeDetections,
      context: buildOverviewContext({
        areas,
        batches,
        equipment,
        importantDetection,
        processSignals,
        sites,
      }),
      dataHealthLabel: health.status === "ok" ? productCopy.dataHealthLabel : health.status,
      importantDetection,
      ok: true as const,
      pendingRecommendations,
    };
  } catch (error) {
    return { message: formatApiError(error), ok: false as const };
  }
}

function selectImportantDetection(detections: Detection[]): Detection | null {
  const severityRank: Record<Detection["severity"], number> = {
    high: 3,
    low: 1,
    medium: 2,
  };

  return (
    [...detections].sort((left, right) => {
      const severityDelta = severityRank[right.severity] - severityRank[left.severity];
      if (severityDelta !== 0) {
        return severityDelta;
      }
      return right.confidence - left.confidence;
    })[0] ?? null
  );
}

function buildOverviewContext({
  areas,
  batches,
  equipment,
  importantDetection,
  processSignals,
  sites,
}: {
  areas: Area[];
  batches: Batch[];
  equipment: Equipment[];
  importantDetection: Detection | null;
  processSignals: ProcessSignal[];
  sites: Site[];
}): OverviewContext {
  const currentBatch =
    batches.find((batch) => batch.status === "running" || batch.status === "held") ?? batches[0];
  const relatedAsset = importantDetection?.related_asset_ids[0];
  const currentEquipment =
    equipment.find((asset) => asset.equipment_id === relatedAsset) ?? equipment[0];
  const currentSignal =
    processSignals.find((signal) => signal.equipment_id === currentEquipment?.equipment_id) ??
    processSignals[0];
  const currentArea =
    areas.find((area) => area.area_id === currentEquipment?.area_id) ??
    areas.find((area) => area.area_id === currentBatch?.area_id) ??
    areas[0];
  const currentSite =
    sites.find((site) => site.site_id === currentArea?.site_id) ??
    sites.find((site) => site.site_id === currentBatch?.site_id) ??
    sites[0];

  return {
    areaName: currentArea?.name ?? "Production area unavailable",
    assetName: currentEquipment?.name ?? "Asset unavailable",
    lastUpdated: importantDetection?.created_at
      ? formatTimestamp(importantDetection.created_at)
      : "Current session",
    lineDescription: currentArea?.description ?? "Line context unavailable",
    productName: currentBatch?.product_name ?? "Product unavailable",
    signalName: currentSignal?.name ?? "Signal unavailable",
    siteDescription: currentSite?.description ?? productCopy.siteSubtitle,
    siteName: currentSite?.name ?? productCopy.siteName,
    workOrderId: importantDetection?.related_work_order_id ?? "Work order unavailable",
  };
}

function formatTimestamp(value: string): string {
  return value.replace("T", " ").replace("Z", " UTC");
}

function severityTone(severity: Detection["severity"]) {
  if (severity === "high") {
    return "danger";
  }
  if (severity === "medium") {
    return "warning";
  }
  return "success";
}

function detectionStatusTone(status: Detection["status"]) {
  if (status === "closed" || status === "acknowledged") {
    return "success";
  }
  if (status === "false_positive") {
    return "draft";
  }
  return "info";
}
