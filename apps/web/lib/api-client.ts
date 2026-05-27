import { apiBaseUrl, getRequestApiBaseUrl } from "./api-config";

export type HealthResponse = {
  status: string;
  source_mode: string;
  storage_backend: string;
  connector_mode: string;
  simulator_backed?: boolean;
  simulator_backed_migration_note?: string;
  events_store: string;
  sentinel_state_dir: string;
  connection_profiles_store?: string;
};

export type Protocol = "opcua" | "mqtt" | "bacnet";

export type ConnectionHealthState =
  | "unknown"
  | "healthy"
  | "degraded"
  | "failed"
  | "disabled";

export type SecretReference = {
  ref?: string;
  configured?: boolean;
  purpose: "username_password" | "token" | "client_key" | "other";
};

export type CertificateReference = {
  ref?: string;
  configured?: boolean;
  purpose: "client_certificate" | "trusted_server_certificate" | "ca_certificate";
};

export type AcquisitionSettings = {
  mode: "poll" | "subscribe";
  poll_interval_seconds?: number;
  subscription_interval_seconds?: number;
};

export type OpcUaConnectionConfig = {
  node_ids: string[];
  namespace_uris?: string[];
  security_mode: "none" | "sign" | "sign_and_encrypt";
  security_policy?: string;
  auth_secret_ref?: SecretReference;
  client_certificate_ref?: CertificateReference;
  trusted_server_certificate_ref?: CertificateReference;
};

export type MqttConnectionConfig = {
  client_id: string;
  topic_filters: string[];
  qos: 0 | 1 | 2;
  use_tls: boolean;
  auth_secret_ref?: SecretReference;
  ca_certificate_ref?: CertificateReference;
  client_certificate_ref?: CertificateReference;
};

export type BacnetConnectionConfig = {
  device_instance: number;
  object_references: string[];
  network_number?: number;
};

export type ProtocolConnectionProfile = {
  id: string;
  name: string;
  protocol: Protocol;
  enabled: boolean;
  description?: string;
  endpoint: string;
  acquisition: AcquisitionSettings;
  mapping_reference: string;
  health_state: ConnectionHealthState;
  created_at: string;
  updated_at: string;
  opcua?: OpcUaConnectionConfig;
  mqtt?: MqttConnectionConfig;
  bacnet?: BacnetConnectionConfig;
};

export type ConnectionTestResult = {
  connection_id: string;
  protocol: Protocol | string;
  status: "healthy" | "failed" | "disabled" | "invalid";
  checked_at: string;
  duration_ms: number;
  message: string;
  diagnostics: Record<string, unknown>;
};

export type Site = {
  site_id: string;
  name: string;
  timezone: string;
  description: string;
};

export type Area = {
  area_id: string;
  site_id: string;
  name: string;
  description: string;
};

export type Equipment = {
  equipment_id: string;
  area_id: string;
  name: string;
  equipment_type: string;
  criticality: "low" | "medium" | "high";
};

export type ProcessSignal = {
  signal_id: string;
  equipment_id: string;
  name: string;
  unit: string;
  normal_min: number;
  normal_max: number;
};

export type FactoryEvent = {
  event_id: string;
  event_type: string;
  schema_version: string;
  timestamp: string;
  source: {
    system: string;
    adapter: string;
    source_event_id: string;
  };
  context: {
    site_id: string;
    area_id: string;
    line_id: string;
    asset_id: string | null;
    batch_id: string | null;
    work_order_id: string | null;
  };
  payload: Record<string, unknown> & {
    signal_id?: string;
    signal_name?: string;
    tag_name?: string;
    quality?: "good" | "uncertain" | "bad";
  };
  metadata: {
    simulated: boolean;
    trace_id: string;
  };
};

export type Batch = {
  batch_id: string;
  site_id: string;
  area_id: string;
  product_name: string;
  status: "planned" | "running" | "completed" | "held" | "released";
  started_at: string;
  ended_at: string | null;
};

export type Detection = {
  detection_id: string;
  detection_type: "quality_drift" | "process_excursion";
  severity: "low" | "medium" | "high";
  status:
    | "new"
    | "investigating"
    | "recommendation_created"
    | "acknowledged"
    | "closed"
    | "false_positive";
  created_at: string;
  time_window_start: string;
  time_window_end: string;
  summary: string;
  confidence: number;
  related_work_order_id: string | null;
  related_asset_ids: string[];
};

export type EvidenceItem = {
  evidence_id: string;
  detection_id: string;
  evidence_type: "process_signal" | "quality_result" | "correlation_window";
  severity: "low" | "medium" | "high";
  timestamp: string;
  title: string;
  description: string;
  source_event_ids: string[];
  related_asset_ids: string[];
  related_batch_ids: string[];
  related_work_order_ids: string[];
  score: number;
};

export type Recommendation = {
  recommendation_id: string;
  detection_id: string;
  status:
    | "draft"
    | "proposed"
    | "needs_review"
    | "approved"
    | "rejected"
    | "deferred"
    | "closed";
  recommended_action: string;
  rationale: string;
  risk_level: "low" | "medium" | "high";
  requires_approval: boolean;
  evidence_ids: string[];
  created_at: string;
};

export type RecommendationDecisionRequest = {
  reviewer: string;
  reason: string;
};

export type ContextQuestionRequest = {
  question: string;
};

export type ContextQuestionSource = {
  type: string;
  id: string;
  label: string;
  href: string;
};

export type ContextQuestionResponse = {
  question: string;
  answer: string;
  confidence: "supported" | "partial" | "unsupported";
  sources: ContextQuestionSource[];
  suggested_questions: string[];
};

export type ApprovalDecision = {
  approval_id: string;
  recommendation_id: string;
  reviewer: string;
  decision: "approved" | "rejected" | "deferred" | "needs_more_evidence";
  reason: string;
  created_at: string;
  timestamp: string;
};

export type AuditEvent = {
  audit_event_id: string;
  timestamp: string;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
};

export type RcaCapaDraft = {
  detection_id: string;
  title: string;
  problem_statement: string;
  evidence_summary: string[];
  recommended_containment: string;
  capa_placeholder: string;
  human_review_required: boolean;
};

type ApiErrorBody = {
  error?: {
    code?: string;
    message?: string;
  };
};

export class ApiClientError extends Error {
  constructor(
    message: string,
    readonly status?: number,
    readonly code?: string,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

export const workbenchApi = {
  getHealth: () => requestJson<HealthResponse>("/health"),
  listConnectionProfiles: () =>
    requestJson<ProtocolConnectionProfile[]>("/connection-profiles"),
  createConnectionProfile: (profile: ProtocolConnectionProfile) =>
    requestJson<ProtocolConnectionProfile>("/connection-profiles", {
      body: JSON.stringify(profile),
      method: "POST",
    }),
  updateConnectionProfile: (profile: ProtocolConnectionProfile) =>
    requestJson<ProtocolConnectionProfile>(
      `/connection-profiles/${encodeURIComponent(profile.id)}`,
      {
        body: JSON.stringify(profile),
        method: "PUT",
      },
    ),
  testConnectionProfile: (connectionId: string) =>
    requestJson<ConnectionTestResult>(
      `/connection-profiles/${encodeURIComponent(connectionId)}/test`,
      {
        method: "POST",
      },
    ),
  listEvents: () => requestJson<FactoryEvent[]>("/events"),
  listSites: () => requestJson<Site[]>("/sites"),
  listAreas: () => requestJson<Area[]>("/areas"),
  listEquipment: () => requestJson<Equipment[]>("/equipment"),
  listProcessSignals: () => requestJson<ProcessSignal[]>("/process-signals"),
  listBatches: () => requestJson<Batch[]>("/batches"),
  askContextQuestion: (request: ContextQuestionRequest) =>
    requestJson<ContextQuestionResponse>("/context/questions", {
      body: JSON.stringify(request),
      method: "POST",
    }),
  listDetections: () => requestJson<Detection[]>("/sentinel/detections"),
  getDetection: (detectionId: string) =>
    requestJson<Detection>(`/sentinel/detections/${encodeURIComponent(detectionId)}`),
  listDetectionEvidence: (detectionId: string) =>
    requestJson<EvidenceItem[]>(
      `/sentinel/detections/${encodeURIComponent(detectionId)}/evidence`,
    ),
  listRecommendations: () => requestJson<Recommendation[]>("/recommendations"),
  getRecommendation: (recommendationId: string) =>
    requestJson<Recommendation>(`/recommendations/${encodeURIComponent(recommendationId)}`),
  listRecommendationDecisions: (recommendationId: string) =>
    requestJson<ApprovalDecision[]>(
      `/recommendations/${encodeURIComponent(recommendationId)}/decisions`,
    ),
  listRecommendationAudit: (recommendationId: string) =>
    requestJson<AuditEvent[]>(`/recommendations/${encodeURIComponent(recommendationId)}/audit`),
  approveRecommendation: (recommendationId: string, request: RecommendationDecisionRequest) =>
    postDecision(recommendationId, "approve", request),
  rejectRecommendation: (recommendationId: string, request: RecommendationDecisionRequest) =>
    postDecision(recommendationId, "reject", request),
  deferRecommendation: (recommendationId: string, request: RecommendationDecisionRequest) =>
    postDecision(recommendationId, "defer", request),
  getRcaCapaDraft: (detectionId: string) =>
    requestJson<RcaCapaDraft>(
      `/reports/rca-capa-drafts/${encodeURIComponent(detectionId)}`,
    ),
};

export function getApiBaseUrl(): string {
  return apiBaseUrl;
}

export function formatApiError(error: unknown): string {
  if (error instanceof ApiClientError) {
    const status = error.status ? ` (${error.status})` : "";
    return `${error.message}${status}`;
  }
  if (error instanceof TypeError) {
    return "The Workbench could not reach the local FIP API.";
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "The API request failed.";
}

function postDecision(
  recommendationId: string,
  decision: "approve" | "reject" | "defer",
  request: RecommendationDecisionRequest,
): Promise<ApprovalDecision> {
  return requestJson<ApprovalDecision>(
    `/recommendations/${encodeURIComponent(recommendationId)}/${decision}`,
    {
      body: JSON.stringify(request),
      method: "POST",
    },
  );
}

async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${getRequestApiBaseUrl()}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      accept: "application/json",
      ...(init.body ? { "content-type": "application/json" } : {}),
      ...init.headers,
    },
  });

  if (!response.ok) {
    throw await buildApiError(response);
  }

  return (await response.json()) as T;
}

async function buildApiError(response: Response): Promise<ApiClientError> {
  const fallback = `API request failed for ${response.url}`;

  try {
    const body = (await response.json()) as ApiErrorBody;
    const message = body.error?.message ?? fallback;
    return new ApiClientError(message, response.status, body.error?.code);
  } catch {
    return new ApiClientError(fallback, response.status);
  }
}
