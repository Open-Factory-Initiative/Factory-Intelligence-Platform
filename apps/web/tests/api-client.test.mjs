import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { access } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import test from "node:test";

const root = fileURLToPath(new URL("..", import.meta.url));
const client = readFileSync(join(root, "lib/api-client.ts"), "utf8");

const requiredEndpoints = [
  "/health",
  "/events",
  "/connection-profiles",
  "/connection-profiles/${encodeURIComponent(profile.id)}",
  "/connection-profiles/${encodeURIComponent(connectionId)}/test",
  "/sites",
  "/areas",
  "/equipment",
  "/process-signals",
  "/batches",
  "/context/questions",
  "/sentinel/detections",
  "/sentinel/detections/${encodeURIComponent(detectionId)}",
  "/sentinel/detections/${encodeURIComponent(detectionId)}/evidence",
  "/recommendations",
  "/recommendations/${encodeURIComponent(recommendationId)}",
  "/recommendations/${encodeURIComponent(recommendationId)}/decisions",
  "/recommendations/${encodeURIComponent(recommendationId)}/audit",
  "/recommendations/${encodeURIComponent(recommendationId)}/${decision}",
  "/reports/rca-capa-drafts/${encodeURIComponent(detectionId)}",
];

test("typed workbench API client covers demo endpoints", () => {
  for (const endpoint of requiredEndpoints) {
    assert.ok(client.includes(endpoint), `missing endpoint: ${endpoint}`);
  }

  assert.match(client, /getHealth/);
  assert.match(client, /source_mode: string/);
  assert.match(client, /storage_backend: string/);
  assert.match(client, /connector_mode: string/);
  assert.match(client, /simulator_backed_migration_note/);
  assert.match(client, /listEvents/);
  assert.match(client, /listConnectionProfiles/);
  assert.match(client, /createConnectionProfile/);
  assert.match(client, /updateConnectionProfile/);
  assert.match(client, /testConnectionProfile/);
  assert.match(client, /listSites/);
  assert.match(client, /listAreas/);
  assert.match(client, /listEquipment/);
  assert.match(client, /listProcessSignals/);
  assert.match(client, /listBatches/);
  assert.match(client, /askContextQuestion/);
  assert.match(client, /export type ContextQuestionResponse/);
  assert.match(client, /confidence: "supported" \| "partial" \| "unsupported"/);
  assert.match(client, /sources: ContextQuestionSource\[\]/);
  assert.match(client, /listDetections/);
  assert.match(client, /getDetection/);
  assert.match(client, /listDetectionEvidence/);
  assert.match(client, /listRecommendations/);
  assert.match(client, /getRecommendation/);
  assert.match(client, /listRecommendationDecisions/);
  assert.match(client, /listRecommendationAudit/);
  assert.match(client, /approveRecommendation/);
  assert.match(client, /rejectRecommendation/);
  assert.match(client, /deferRecommendation/);
  assert.match(client, /getRcaCapaDraft/);
  assert.match(client, /export type AuditEvent/);
  assert.match(client, /export type FactoryEvent/);
  assert.match(client, /export type ProtocolConnectionProfile/);
  assert.match(client, /export type ConnectionTestResult/);
  assert.match(client, /export type ProcessSignal/);
  assert.match(client, /details: Record<string, unknown>/);
});

test("API client posts governed recommendation decisions as JSON", () => {
  assert.match(client, /method: "POST"/);
  assert.match(client, /body: JSON.stringify\(request\)/);
  assert.match(client, /"content-type": "application\/json"/);
});

test("API errors and route loading states are user-visible", async () => {
  assert.match(client, /formatApiError/);
  assert.match(client, /ApiClientError/);

  const stateComponent = readFileSync(join(root, "app/components/demo-state.tsx"), "utf8");
  assert.match(stateComponent, /API connection issue/);
  assert.match(stateComponent, /aria-busy="true"/);

  await Promise.all([
    access(join(root, "app/loading.tsx")),
    access(join(root, "app/detections/loading.tsx")),
    access(join(root, "app/recommendations/loading.tsx")),
    access(join(root, "app/rca-capa-draft/loading.tsx")),
  ]);
});
