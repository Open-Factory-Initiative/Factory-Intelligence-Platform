import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { access } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import test from "node:test";

const root = fileURLToPath(new URL("..", import.meta.url));

const requiredRoutes = [
  "app/page.tsx",
  "app/context-question-panel.tsx",
  "app/process-sentinel/page.tsx",
  "app/connections/page.tsx",
  "app/connections/connections-workspace.tsx",
  "app/protocol-diagnostics/page.tsx",
  "app/protocol-diagnostics/protocol-diagnostics-workspace.tsx",
  "app/protocol-diagnostics/loading.tsx",
  "app/tag-source-browser/page.tsx",
  "app/tag-source-browser/tag-source-browser-workspace.tsx",
  "app/tag-source-browser/loading.tsx",
  "app/detections/page.tsx",
  "app/detections/[detectionId]/page.tsx",
  "app/recommendations/page.tsx",
  "app/rca-capa-draft/page.tsx",
];

test("workbench placeholder routes exist", async () => {
  await Promise.all(requiredRoutes.map((route) => access(join(root, route))));
});

test("navigation includes the required workbench routes", () => {
  const layout = readFileSync(join(root, "app/layout.tsx"), "utf8");
  const navigation = readFileSync(join(root, "app/components/operator-navigation.tsx"), "utf8");
  const shell = `${layout}\n${navigation}`;

  assert.match(layout, /Skip to main content/);
  assert.match(layout, /id="main-content"/);
  assert.match(layout, /operator-shell/);
  assert.match(layout, /operator-sidebar/);
  assert.match(layout, /Workbench navigation/);
  assert.match(layout, /Global operations toolbar/);
  assert.match(layout, /Configure Connections/);
  assert.match(shell, /Platform/);
  assert.match(shell, /label: "Platform"/);
  assert.match(shell, /Sentinel workflows/);
  assert.match(shell, /Overview/);
  assert.match(shell, /href: "\/"/);
  assert.match(shell, /Process Sentinel/);
  assert.match(shell, /href: "\/process-sentinel"/);
  assert.match(shell, /Detections/);
  assert.match(shell, /Recommendations/);
  assert.match(shell, /RCA\/CAPA/);
  assert.match(shell, /Protocol operations/);
  assert.match(shell, /Connections/);
  assert.match(shell, /href: "\/connections"/);
  assert.match(shell, /Protocol Diagnostics/);
  assert.match(shell, /href: "\/protocol-diagnostics"/);
  assert.match(shell, /Tag\/Source Browser/);
  assert.match(shell, /href: "\/tag-source-browser"/);
  assert.match(navigation, /usePathname/);
  assert.match(navigation, /aria-current/);
  assert.doesNotMatch(layout, /Workbench status strip/);
  assert.doesNotMatch(layout, /status-strip/);
  assert.doesNotMatch(layout, /Data freshness/);
  assert.doesNotMatch(layout, /Historian/);
  assert.doesNotMatch(layout, /sidebar-config-link/);
  assert.match(layout, /Configure Connections/);
  assert.doesNotMatch(layout, /DemoDataBadge/);
  assert.doesNotMatch(layout, new RegExp("simulator-" + "backed", "i"));
});

test("tag source browser supports read-only source inspection and filters", () => {
  const page = readFileSync(join(root, "app/tag-source-browser/page.tsx"), "utf8");
  const workspace = readFileSync(
    join(root, "app/tag-source-browser/tag-source-browser-workspace.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");
  const client = readFileSync(join(root, "lib/api-client.ts"), "utf8");
  const appReadme = readFileSync(join(root, "README.md"), "utf8");
  const e2e = readFileSync(join(root, "e2e/operations-workbench-demo.spec.ts"), "utf8");

  assert.match(page, /listConnectionProfiles/);
  assert.match(page, /listProcessSignals/);
  assert.match(page, /listEquipment/);
  assert.match(page, /listAreas/);
  assert.match(page, /listEvents/);
  assert.match(page, /Promise\.all/);
  assert.match(page, /TagSourceBrowserWorkspace/);
  assert.match(workspace, /Tag\/Source Browser/);
  assert.match(workspace, /Grouped source inventory/);
  assert.match(workspace, /Search tags, topics, objects, connections/);
  assert.match(workspace, /Filter by protocol/);
  assert.match(workspace, /Filter by mapping status/);
  assert.match(workspace, /Filter by mapped area/);
  assert.match(workspace, /Filter by mapped asset/);
  assert.match(workspace, /Filter by quality or status/);
  assert.match(workspace, /Search source entries/);
  assert.match(workspace, /SummaryStrip/);
  assert.match(workspace, /computeSummary/);
  assert.match(workspace, /groupBySource/);
  assert.match(workspace, /groupByConnection/);
  assert.match(workspace, /groupByAsset/);
  assert.match(workspace, /groupByFactoryEvent/);
  assert.match(workspace, /Grouped by:/);
  assert.match(workspace, /Flat list/);
  assert.match(workspace, /SourceDetailsDrawer/);
  assert.match(workspace, /Source Details/);
  assert.match(workspace, /Copy source\/tag/);
  assert.match(workspace, /Copy source URI\/path/);
  assert.match(workspace, /Copy FactoryEvent ID\/context/);
  assert.match(workspace, /mapped/);
  assert.match(workspace, /unmapped/);
  assert.match(workspace, /invalid/);
  assert.match(workspace, /disabled/);
  assert.match(workspace, /stale/);
  assert.match(workspace, /good/);
  assert.match(workspace, /uncertain/);
  assert.match(workspace, /bad/);
  assert.match(workspace, /No configured source entries are available yet/);
  assert.match(workspace, /No sources match the current filters/);
  assert.match(workspace, /Open FactoryEvent/);
  assert.match(workspace, /Mapping required before FactoryEvent context is available/);
  assert.match(workspace, /Mapped to/);
  assert.match(workspace, /no normalized FactoryEvent has been observed yet/);
  assert.match(workspace, /sourceReferencesForProfile/);
  assert.match(workspace, /findMappedSignal/);
  assert.match(workspace, /findLatestFactoryEvent/);
  assert.doesNotMatch(workspace, /endpoint/);
  assert.doesNotMatch(workspace, /auth_secret_ref/);
  assert.doesNotMatch(workspace, /client_certificate_ref/);
  assert.doesNotMatch(workspace, /Start ingestion/);
  assert.doesNotMatch(workspace, /writeback/);
  assert.match(client, /export type FactoryEvent/);
  assert.match(client, /listEvents/);
  assert.match(styles, /tag-source-browser-workspace/);
  assert.match(styles, /source-filter-toolbar/);
  assert.match(styles, /source-summary-strip/);
  assert.match(styles, /segmented-control/);
  assert.match(styles, /source-result-group/);
  assert.match(styles, /source-details-drawer/);
  assert.match(styles, /source-browser-table/);
  assert.match(appReadme, /\/tag-source-browser/);
  assert.match(e2e, /tag-source-browser/);
  assert.match(e2e, /Source Details/);
  assert.match(e2e, /No sources match the current filters/);
});

test("protocol diagnostics page uses FIP API data and searchable mapping UI", () => {
  const page = readFileSync(join(root, "app/protocol-diagnostics/page.tsx"), "utf8");
  const workspace = readFileSync(
    join(root, "app/protocol-diagnostics/protocol-diagnostics-workspace.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");
  const client = readFileSync(join(root, "lib/api-client.ts"), "utf8");
  const e2e = readFileSync(join(root, "e2e/operations-workbench-demo.spec.ts"), "utf8");

  assert.match(page, /getHealth/);
  assert.match(page, /listConnectionProfiles/);
  assert.match(page, /listProcessSignals/);
  assert.match(page, /testConnectionProfile/);
  assert.match(page, /Promise\.all/);
  assert.match(page, /ProtocolDiagnosticsWorkspace/);
  assert.match(workspace, /Protocol Diagnostics/);
  assert.match(workspace, /Protocol and platform health/);
  assert.match(workspace, /Connection Diagnostics/);
  assert.match(workspace, /Configured connection status/);
  assert.match(workspace, /Last test result/);
  assert.match(workspace, /Error or next step/);
  assert.match(workspace, /Source Mapping Table/);
  assert.match(workspace, /Search mappings/);
  assert.match(workspace, /No configured connections were returned by the FIP API/);
  assert.match(workspace, /No protocol source mappings are available yet/);
  assert.match(workspace, /No mappings match the current search/);
  assert.match(workspace, /OPC-UA/);
  assert.match(workspace, /MQTT/);
  assert.match(workspace, /BACnet/);
  assert.match(workspace, /API/);
  assert.match(workspace, /Ingestion/);
  assert.match(workspace, /Local Demo-Factory validation next steps/);
  assert.match(workspace, /docker compose ps/);
  assert.match(workspace, /tests\/test_protocol_services\.py/);
  assert.match(workspace, /This page reads FIP API data only/);
  assert.doesNotMatch(workspace, /Start ingestion/);
  assert.doesNotMatch(workspace, /writeback/);
  assert.match(client, /export type ProcessSignal/);
  assert.match(styles, /protocol-diagnostics-workspace/);
  assert.match(styles, /diagnostics-card-grid/);
  assert.match(styles, /search-field/);
  assert.match(e2e, /protocol-diagnostics/);
  assert.match(e2e, /Source Mapping Table/);
  assert.match(e2e, /Connection profile is disabled; no protocol test was attempted/);
});

test("connections page supports read-only protocol profile setup", () => {
  const page = readFileSync(join(root, "app/connections/page.tsx"), "utf8");
  const workspace = readFileSync(
    join(root, "app/connections/connections-workspace.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.doesNotMatch(page, /Read-only connection management/);
  assert.doesNotMatch(page, /Configured API target/);
  assert.doesNotMatch(page, /Test connection only checks/);
  assert.match(page, /listConnectionProfiles/);
  assert.match(page, /ConnectionsWorkspace/);
  assert.match(workspace, /Protocol Operations/);
  assert.match(workspace, /Connections/);
  assert.match(workspace, /Add connection profile/);
  assert.match(workspace, /Profile definition/);
  assert.match(workspace, /role="dialog"/);
  assert.doesNotMatch(workspace, /Configured connections/);
  assert.doesNotMatch(workspace, /Connection profiles/);
  assert.match(workspace, /Connection display name/);
  assert.match(workspace, /Connection status/);
  assert.match(workspace, /connection-name-link/);
  assert.match(workspace, /href={`#connection-profile-/);
  assert.match(workspace, /profileToFormState/);
  assert.match(workspace, /OPC-UA controls/);
  assert.match(workspace, /MQTT controls/);
  assert.match(workspace, /BACnet controls/);
  assert.match(workspace, /Secret reference ID/);
  assert.match(workspace, /raw passwords, tokens, private keys, or certificate/);
  assert.match(workspace, /createConnectionProfile/);
  assert.match(workspace, /updateConnectionProfile/);
  assert.match(workspace, /testConnectionProfile/);
  assert.match(workspace, /Validation errors/);
  assert.match(workspace, /Last test result/);
  assert.match(workspace, /Enabled for read-only diagnostics/);
  assert.match(workspace, /does not start ingestion/);
  assert.match(workspace, /does not\s+write to PLC/);
  assert.doesNotMatch(workspace, /Start ingestion/);
  assert.doesNotMatch(workspace, /writeback controls/);
  assert.match(styles, /connections-workspace/);
  assert.match(styles, /connection-table/);
  assert.match(styles, /modal-backdrop/);
  assert.doesNotMatch(workspace, /connections-actions/);
});

test("operator shell uses the production operations console palette", () => {
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(styles, /--background: #eef2f6/);
  assert.match(styles, /--surface: #ffffff/);
  assert.match(styles, /--text: #16202a/);
  assert.match(styles, /--muted: #526579/);
  assert.match(styles, /--border: #d3dee7/);
  assert.match(styles, /--nav: #07111b/);
  assert.match(styles, /--nav-2: #101f2b/);
  assert.match(styles, /--accent: #0f766e/);
  assert.match(styles, /--warning: #b45309/);
  assert.match(styles, /--danger: #b91c1c/);
  assert.match(styles, /background: var\(--nav\)/);
  assert.match(styles, /background: var\(--nav-2\)/);
  assert.match(styles, /operator-topbar/);
  assert.match(styles, /sentinel-workbench-grid/);
});

test("overview page contains production operations dashboard content", () => {
  const overview = readFileSync(join(root, "app/page.tsx"), "utf8");
  const contextQuestion = readFileSync(join(root, "app/context-question-panel.tsx"), "utf8");
  const demoState = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  const productCopy = readFileSync(join(root, "lib/product-copy.ts"), "utf8");

  assert.match(overview, /ContextQuestionPanel/);
  assert.match(contextQuestion, /Ask about current factory context/);
  assert.match(contextQuestion, /workbenchApi\.askContextQuestion/);
  assert.match(contextQuestion, /Context answer sources/);
  assert.match(contextQuestion, /suggested_questions/);
  assert.match(contextQuestion, /supported/);
  assert.match(contextQuestion, /partial/);
  assert.match(contextQuestion, /unsupported/);
  assert.match(productCopy, /Greenville Manufacturing Site/);
  assert.match(productCopy, /Process quality monitoring and recommendation review workspace/);
  assert.match(overview, /Current operational state/);
  assert.match(overview, /Active Cases/);
  assert.match(overview, /Pending Reviews/);
  assert.match(overview, /Factory Context/);
  assert.match(overview, /FactoryContextGraph/);
  assert.match(overview, /Connected operational graph/);
  assert.match(overview, /Operational Context/);
  assert.match(overview, /Priority case/);
  assert.match(overview, /Review case/);
  assert.match(overview, /Integration & Governance/);
  assert.match(overview, /listProcessSignals/);
  assert.match(overview, /selectImportantDetection/);
  assert.doesNotMatch(overview, /hero/);
  assert.doesNotMatch(overview, /overview-kpi-strip/);
  assert.doesNotMatch(overview, /ApiConnectionBanner/);
  assert.doesNotMatch(overview, /API base URL/);
  assert.match(demoState, /Integration details/);
  assert.match(demoState, /Integration endpoint/);
  assert.match(demoState, /productCopy\.dataSourceLabel/);
  assert.match(demoState, /validation data source/);
});

test("process sentinel has an operations workbench route separate from overview", () => {
  const route = readFileSync(join(root, "app/process-sentinel/page.tsx"), "utf8");
  const readme = readFileSync(join(root, "README.md"), "utf8");
  const ia = readFileSync(
    join(root, "../../docs/demo/OPERATIONS_WORKBENCH_INFORMATION_ARCHITECTURE.md"),
    "utf8",
  );

  assert.match(route, /Process Sentinel/);
  assert.match(route, /Detection Queue/);
  assert.match(route, /Selected Finding/);
  assert.match(route, /Evidence Timeline/);
  assert.match(route, /Governed Recommendation/);
  assert.match(route, /Configure Connections/);
  assert.match(route, /listDetectionEvidence/);
  assert.match(route, /listRecommendations/);
  assert.match(route, /listEquipment/);
  assert.match(readme, /\/process-sentinel/);
  assert.match(ia, /\/process-sentinel/);
  assert.match(ia, /Overview is global factory context/);
});

test("detections pages contain list and detail content", () => {
  const list = readFileSync(join(root, "app/detections/page.tsx"), "utf8");
  const detail = readFileSync(join(root, "app/detections/[detectionId]/page.tsx"), "utf8");
  const client = readFileSync(join(root, "lib/api-client.ts"), "utf8");
  const demoState = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(list, /Process Sentinel cases generated from monitored process signals/);
  assert.match(list, /detection.summary/);
  assert.match(list, /detection.severity/);
  assert.match(list, /detection.confidence/);
  assert.match(list, /detection.status/);
  assert.match(list, /StatusBadge/);
  assert.match(list, /severityTone/);
  assert.match(list, /detectionStatusTone/);
  assert.match(list, /formatTimeWindow/);
  assert.match(list, /related_work_order_id/);
  assert.match(list, /related_asset_ids/);
  assert.match(list, /Evidence count/);
  assert.match(list, /Review case/);
  assert.match(detail, /Detection detail/);
  assert.match(detail, /getDetection/);
  assert.match(detail, /Detection not found/);
  assert.match(detail, /Detection type/);
  assert.match(detail, /Why this was flagged/);
  assert.match(detail, /buildFlagExplanation/);
  assert.match(detail, /Evidence timeline/);
  assert.match(detail, /listDetectionEvidence/);
  assert.match(detail, /sortEvidenceChronologically/);
  assert.match(detail, /What this means/);
  assert.match(detail, /No evidence available/);
  assert.match(detail, /item\.severity/);
  assert.match(detail, /Score \/ relevance/);
  assert.match(detail, /Related assets/);
  assert.match(detail, /Related batches/);
  assert.match(detail, /Related work orders/);
  assert.match(detail, /Source event IDs/);
  assert.match(detail, /related_asset_ids/);
  assert.match(detail, /related_batch_ids/);
  assert.match(detail, /related_work_order_ids/);
  assert.match(client, /severity: "low" \| "medium" \| "high"/);
  assert.match(client, /related_asset_ids: string\[\]/);
  assert.match(client, /related_batch_ids: string\[\]/);
  assert.match(client, /related_work_order_ids: string\[\]/);
  assert.match(styles, /evidence-process-signal/);
  assert.match(styles, /evidence-quality-result/);
  assert.match(styles, /evidence-correlation-window/);
  assert.match(detail, /Recommendation review/);
  assert.match(detail, /recommendations\?detection_id=/);
  assert.match(detail, /RCA\/CAPA draft/);
  assert.match(detail, /rca-capa-draft\?detection_id=/);
  assert.doesNotMatch(detail, new RegExp("simulator-" + "backed", "i"));
  assert.match(detail, /Linked evidence/);
  assert.match(demoState, /function StatusBadge/);
  assert.match(styles, /status-badge/);
  assert.match(styles, /status-badge-danger/);
  assert.match(styles, /status-badge-warning/);
  assert.match(styles, /status-badge-info/);
});

test("recommendation page contains governed review panel", () => {
  const page = readFileSync(join(root, "app/recommendations/page.tsx"), "utf8");
  const panel = readFileSync(
    join(root, "app/recommendations/recommendation-review-panel.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(page, /searchParams/);
  assert.match(page, /detection_id/);
  assert.match(page, /selectRecommendation/);
  assert.match(page, /RecommendationReviewPanel/);
  assert.match(page, /Recommendations are advisory decision support/);
  assert.match(page, /rca-capa-draft\?detection_id=/);
  assert.match(panel, /Reviewer Name/);
  assert.match(panel, /Decision reason/);
  assert.match(panel, /Approve/);
  assert.match(panel, /Reject/);
  assert.match(panel, /Defer/);
  assert.match(panel, /approveRecommendation/);
  assert.match(panel, /rejectRecommendation/);
  assert.match(panel, /deferRecommendation/);
  assert.match(panel, /Disposition recorded/);
  assert.match(panel, /Recommendation ID/);
  assert.match(panel, /decisionResult\.recommendation_id/);
  assert.match(panel, /Reviewer:/);
  assert.match(panel, /Decision timestamp/);
  assert.match(panel, /validated production audit record/);
  assert.match(panel, /Updated status/);
  assert.match(panel, /Linked evidence IDs/);
  assert.match(panel, /StatusBadge/);
  assert.match(panel, /recommendationStatusTone/);
  assert.match(panel, /riskTone/);
  assert.match(styles, /recommendation-review-panel/);
  assert.match(styles, /review-actions/);
  assert.match(styles, /decision-result/);
});

test("RCA CAPA page contains selected detection draft preview", () => {
  const page = readFileSync(join(root, "app/rca-capa-draft/page.tsx"), "utf8");
  const copyButton = readFileSync(
    join(root, "app/rca-capa-draft/draft-copy-button.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(page, /searchParams/);
  assert.match(page, /detection_id/);
  assert.match(page, /getRcaCapaDraft/);
  assert.match(page, /Draft not found/);
  assert.match(page, /Problem statement/);
  assert.match(page, /Evidence summary/);
  assert.match(page, /Recommended containment/);
  assert.match(page, /CAPA placeholder/);
  assert.match(page, /Human review/);
  assert.match(page, /System submission/);
  assert.match(page, /Not submitted/);
  assert.match(page, /DraftCopyButton/);
  assert.match(page, /formatDraftForCopy/);
  assert.match(page, /StatusBadge/);
  assert.match(copyButton, /navigator\.clipboard\.writeText/);
  assert.match(copyButton, /Copy draft/);
  assert.match(styles, /rca-draft-card/);
  assert.match(styles, /draft-section/);
  assert.match(styles, /draft-copy/);
});

test("app shell keeps integration endpoint details in diagnostics copy", () => {
  const config = readFileSync(join(root, "lib/api-config.ts"), "utf8");
  const client = readFileSync(join(root, "lib/api-client.ts"), "utf8");
  const demoState = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  const readme = readFileSync(join(root, "README.md"), "utf8");

  assert.match(config, /NEXT_PUBLIC_API_BASE_URL/);
  assert.match(config, /FIP_API_URL/);
  assert.match(config, /getRequestApiBaseUrl/);
  assert.match(config, /typeof window !== "undefined"/);
  assert.match(client, /apiBaseUrl/);
  assert.match(client, /getRequestApiBaseUrl\(\)/);
  assert.match(client, /local FIP API/);
  assert.match(config, /http:\/\/127\.0\.0\.1:8000/);
  assert.match(demoState, /Integration details/);
  assert.match(demoState, /Integration endpoint/);
  assert.doesNotMatch(demoState, /Synthetic local scenario; not real plant data/);
  assert.match(readme, /NEXT_PUBLIC_API_BASE_URL/);
});

test("workbench state panels distinguish operational data gaps from API failures", () => {
  const demoState = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  const overview = readFileSync(join(root, "app/page.tsx"), "utf8");
  const detections = readFileSync(join(root, "app/detections/page.tsx"), "utf8");
  const detail = readFileSync(join(root, "app/detections/[detectionId]/page.tsx"), "utf8");
  const recommendations = readFileSync(join(root, "app/recommendations/page.tsx"), "utf8");
  const draft = readFileSync(join(root, "app/rca-capa-draft/page.tsx"), "utf8");
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(demoState, /role="alert"/);
  assert.match(demoState, /role="status"/);
  assert.match(demoState, /aria-busy="true"/);
  assert.match(demoState, /MissingDataPanel/);
  assert.match(demoState, /loading-panel/);
  assert.match(overview, /current operational state/);
  assert.match(detections, /No Process Sentinel cases are available for the current operational state yet/);
  assert.match(detections, /Verify the validation data source and service health/);
  assert.match(detail, /Detection not found/);
  assert.match(detail, /No evidence available/);
  assert.match(detail, /manufacturing data service/);
  assert.match(recommendations, /No recommendations returned/);
  assert.match(recommendations, /No linked recommendation found/);
  assert.match(recommendations, /current operational state yet/);
  assert.match(draft, /Draft not found/);
  assert.match(draft, /No detection available for draft preview/);
  assert.match(draft, /manufacturing data service/);
  assert.match(styles, /missing-data-panel/);
  assert.match(styles, /min-height: 260px/);
});

test("workbench runtime copy points to operational sources and integration recovery", () => {
  const files = [
    "app/layout.tsx",
    "app/page.tsx",
    "app/components/demo-state.tsx",
    "app/detections/page.tsx",
    "app/detections/[detectionId]/page.tsx",
    "app/recommendations/page.tsx",
    "app/recommendations/recommendation-review-panel.tsx",
    "app/rca-capa-draft/page.tsx",
    "lib/api-client.ts",
  ];
  const combined = files.map((file) => readFileSync(join(root, file), "utf8")).join("\n");

  assert.match(combined, /manufacturing data service/);
  assert.match(combined, /validation data source/);
  assert.match(combined, /The Workbench could not reach the configured manufacturing data service/);
  assert.match(combined, /advisory decision support/);
  assert.match(combined, /human-reviewed RCA\/CAPA draft/);
  assert.doesNotMatch(combined, new RegExp("simulator-" + "backed", "i"));
  assert.doesNotMatch(combined, new RegExp("rerun make" + " demo", "i"));
  assert.doesNotMatch(combined, new RegExp("make " + "demo-data", "i"));
  assert.doesNotMatch(combined, new RegExp("local simulator-" + "backed API", "i"));
});

test("accessibility baseline covers landmarks, focus, forms, badges, and timeline order", () => {
  const layout = readFileSync(join(root, "app/layout.tsx"), "utf8");
  const navigation = readFileSync(join(root, "app/components/operator-navigation.tsx"), "utf8");
  const demoState = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  const detail = readFileSync(join(root, "app/detections/[detectionId]/page.tsx"), "utf8");
  const panel = readFileSync(
    join(root, "app/recommendations/recommendation-review-panel.tsx"),
    "utf8",
  );
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  assert.match(layout, /className="skip-link"/);
  assert.match(layout, /<main className="page-shell" id="main-content"/);
  assert.match(navigation, /nav aria-label="Primary navigation"/);
  assert.match(layout, /aside className="operator-sidebar"/);
  assert.doesNotMatch(layout, /section className="status-strip"/);
  assert.match(demoState, /status-badge-label/);
  assert.match(detail, /aria-label="Evidence timeline ordered oldest to newest"/);
  assert.match(detail, /<ol/);
  assert.match(detail, /<time dateTime=/);
  assert.match(detail, /className="sr-only"/);
  assert.match(panel, /aria-busy=\{isSubmitting\}/);
  assert.match(panel, /aria-describedby="decision-form-help decision-submit-status"/);
  assert.match(panel, /id="decision-form-help"/);
  assert.match(panel, /id="decision-submit-status"/);
  assert.match(panel, /Decision actions are disabled until reviewer and reason are entered/);
  assert.match(styles, /\.skip-link/);
  assert.match(styles, /\.operator-sidebar/);
  assert.doesNotMatch(styles, /\.sidebar-config-link/);
  assert.match(styles, /:focus-visible/);
  assert.match(styles, /\.sr-only/);
  assert.match(styles, /--focus-ring: #9ee1d9/);
  assert.match(styles, /outline: 3px solid var\(--focus-ring\)/);

  const contrastPairs = [
    ["#16202a", "#ffffff", "body text on cards"],
    ["#526579", "#ffffff", "muted text on cards"],
    ["#0b5d57", "#d7f4eb", "success badge"],
    ["#b45309", "#fff3d6", "warning badge"],
    ["#b91c1c", "#fde2e2", "danger badge"],
    ["#1e40af", "#dbeafe", "info badge"],
    ["#ffffff", "#0f766e", "primary action"],
  ];

  for (const [foreground, background, label] of contrastPairs) {
    assert.ok(
      contrastRatio(foreground, background) >= 4.5,
      `${label} contrast should be at least 4.5:1`,
    );
  }
});

test("operations workbench docs link to the demo runbook", async () => {
  const rootReadme = readFileSync(join(root, "..", "..", "README.md"), "utf8");
  const appReadme = readFileSync(join(root, "README.md"), "utf8");
  const manufacturerRunbook = readFileSync(
    join(root, "..", "..", "docs/demo/MANUFACTURER_DEMO_RUNBOOK.md"),
    "utf8",
  );
  const operationsRunbookPath = join(
    root,
    "..",
    "..",
    "docs/demo/OPERATIONS_WORKBENCH_DEMO_RUNBOOK.md",
  );
  const operationsRunbook = readFileSync(operationsRunbookPath, "utf8");

  await access(operationsRunbookPath);
  assert.match(rootReadme, /docs\/demo\/OPERATIONS_WORKBENCH_DEMO_RUNBOOK\.md/);
  assert.match(appReadme, /OPERATIONS_WORKBENCH_DEMO_RUNBOOK\.md/);
  assert.match(manufacturerRunbook, /OPERATIONS_WORKBENCH_DEMO_RUNBOOK\.md/);
  assert.match(operationsRunbook, /external Demo-Factory protocol data/);
  assert.match(operationsRunbook, /read-only connector worker/);
  assert.match(operationsRunbook, /governed recommendation/);
  assert.match(operationsRunbook, /Do not claim production readiness/);
});

test("demo polish keeps pages readable without raw JSON panels", () => {
  const appFiles = [
    "app/page.tsx",
    "app/detections/page.tsx",
    "app/detections/[detectionId]/page.tsx",
    "app/recommendations/page.tsx",
    "app/recommendations/recommendation-review-panel.tsx",
    "app/rca-capa-draft/page.tsx",
  ];
  const styles = readFileSync(join(root, "app/globals.css"), "utf8");

  for (const file of appFiles) {
    const content = readFileSync(join(root, file), "utf8");
    assert.doesNotMatch(content, /<pre\b/);
    assert.doesNotMatch(content, /JSON\.stringify/);
  }

  assert.match(styles, /badge-row/);
  assert.match(styles, /max-width: 1340px/);
  assert.match(styles, /metric-grid/);
});

function contrastRatio(foreground, background) {
  const fg = relativeLuminance(hexToRgb(foreground));
  const bg = relativeLuminance(hexToRgb(background));
  const lighter = Math.max(fg, bg);
  const darker = Math.min(fg, bg);
  return (lighter + 0.05) / (darker + 0.05);
}

function hexToRgb(value) {
  const normalized = value.replace("#", "");
  return [0, 2, 4].map((offset) =>
    Number.parseInt(normalized.slice(offset, offset + 2), 16),
  );
}

function relativeLuminance(rgb) {
  const [red, green, blue] = rgb.map((channel) => {
    const normalized = channel / 255;
    return normalized <= 0.03928
      ? normalized / 12.92
      : ((normalized + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}
