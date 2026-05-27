import Link from "next/link";

import {
  ApiErrorPanel,
  StatusBadge,
} from "./components/demo-state";
import { ContextQuestionPanel } from "./context-question-panel";
import {
  type Area,
  type Batch,
  type Detection,
  type Equipment,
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
    <>
      <section className="hero">
        <div className="hero-copy">
          <h1>{overview.ok ? overview.context.siteName : productCopy.siteName}</h1>
          <ContextQuestionPanel />
          <p className="lead">
            {overview.ok
              ? overview.context.siteDescription
              : productCopy.siteSubtitle}
          </p>
          <div className="hero-actions">
            <Link className="primary-action" href="/detections">
              View active case
            </Link>
          </div>
        </div>
        <aside className="status-panel" aria-label="Operational status">
          <div className="status-row">
            <span className="status-label">Environment</span>
            <span className="status-value">{productCopy.environmentLabel}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Data source</span>
            <span className="status-value">{productCopy.dataSourceLabel}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Writeback policy</span>
            <span className="status-value">{productCopy.writebackPolicyLabel}</span>
          </div>
          <div className="status-row">
            <span className="status-label">Data health</span>
            <span className="status-value">
              <StatusBadge
                tone={overview.ok ? "success" : "danger"}
                value={overview.ok ? overview.dataHealthLabel : "Unavailable"}
              />
            </span>
          </div>
        </aside>
      </section>

      {!overview.ok ? <ApiErrorPanel message={overview.message} /> : null}

      {overview.ok ? (
        <section className="overview-kpi-strip" aria-label="Current operational state">
          <article className="metric-card">
            <span className="status-label">Active Cases</span>
            <strong>{overview.activeDetections.length}</strong>
          </article>
          <article className="metric-card">
            <span className="status-label">Pending Reviews</span>
            <strong>{overview.pendingRecommendations.length}</strong>
          </article>
          <article className="metric-card">
            <span className="status-label">Data Health</span>
            <strong>{overview.dataHealthLabel}</strong>
          </article>
          <article className="metric-card">
            <span className="status-label">Last Updated</span>
            <strong>{overview.context.lastUpdated}</strong>
          </article>
        </section>
      ) : null}

      {overview.ok ? (
        <section className="overview-grid" aria-label="Factory operations overview">
          <article className="overview-panel context-panel">
            <span className="status-label">Operational Context</span>
            <h2>{overview.context.areaName}</h2>
            <dl className="context-list">
              <div>
                <dt>Line</dt>
                <dd>{overview.context.lineDescription}</dd>
              </div>
              <div>
                <dt>Asset</dt>
                <dd>{overview.context.assetName}</dd>
              </div>
              <div>
                <dt>Work order</dt>
                <dd>{overview.context.workOrderId}</dd>
              </div>
              <div>
                <dt>Product</dt>
                <dd>{overview.context.productName}</dd>
              </div>
            </dl>
          </article>

          <div className="overview-metrics" aria-label="Integration and policy status">
            <article className="metric-card">
              <span className="status-label">Data source</span>
              <strong>{productCopy.dataSourceLabel}</strong>
              <p>Status: {productCopy.integrationStatusLabel}</p>
            </article>
            <article className="metric-card">
              <span className="status-label">Writeback policy</span>
              <strong>{productCopy.writebackPolicyLabel}</strong>
              <p>{productCopy.writebackPolicyDetail}</p>
            </article>
          </div>

          <article className="overview-panel detection-panel">
            <div>
              <span className="status-label">Priority case</span>
              {overview.importantDetection ? (
                <>
                  <h2>{overview.importantDetection.summary}</h2>
                  <div className="badge-row" aria-label="Important detection status">
                    <StatusBadge
                      label="Severity"
                      tone={severityTone(overview.importantDetection.severity)}
                      value={overview.importantDetection.severity}
                    />
                    <StatusBadge
                      label="Status"
                      tone={detectionStatusTone(overview.importantDetection.status)}
                      value={overview.importantDetection.status}
                    />
                    <StatusBadge
                      label="Confidence"
                      tone="info"
                      value={`${Math.round(
                        overview.importantDetection.confidence * 100,
                      )}%`}
                    />
                  </div>
                </>
              ) : (
                <>
                  <h2>No active detections</h2>
                  <p>
                    No active Process Sentinel cases are available in the
                    current operational state.
                  </p>
                </>
              )}
            </div>
            <Link className="secondary-action" href="/detections">
              Review case
            </Link>
          </article>
        </section>
      ) : null}
    </>
  );
}

async function loadOverview() {
  try {
    const [health, sites, areas, equipment, batches, detections, recommendations] =
      await Promise.all([
        workbenchApi.getHealth(),
        workbenchApi.listSites(),
        workbenchApi.listAreas(),
        workbenchApi.listEquipment(),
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
      context: buildOverviewContext({ areas, batches, equipment, importantDetection, sites }),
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
    medium: 2,
    low: 1,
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
  sites,
}: {
  areas: Area[];
  batches: Batch[];
  equipment: Equipment[];
  importantDetection: Detection | null;
  sites: Site[];
}) {
  const currentBatch =
    batches.find((batch) => batch.status === "running" || batch.status === "held") ?? batches[0];
  const relatedAsset = importantDetection?.related_asset_ids[0];
  const currentEquipment =
    equipment.find((asset) => asset.equipment_id === relatedAsset) ?? equipment[0];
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
