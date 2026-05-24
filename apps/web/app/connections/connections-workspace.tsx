"use client";

import { type FormEvent, useState } from "react";

import { StatusBadge } from "../components/demo-state";
import {
  type ConnectionTestResult,
  type Protocol,
  type ProtocolConnectionProfile,
  formatApiError,
  workbenchApi,
} from "../../lib/api-client";

type ConnectionsWorkspaceProps = {
  initialProfiles: ProtocolConnectionProfile[];
};

type FormState = {
  acquisitionSeconds: string;
  bacnetDeviceInstance: string;
  bacnetNetworkNumber: string;
  bacnetObjectReferences: string;
  description: string;
  enabled: boolean;
  endpoint: string;
  id: string;
  mappingReference: string;
  mqttClientId: string;
  mqttQos: "0" | "1" | "2";
  mqttTopicFilters: string;
  mqttUseTls: boolean;
  name: string;
  opcuaNamespaceUris: string;
  opcuaNodeIds: string;
  opcuaSecurityMode: "none" | "sign" | "sign_and_encrypt";
  opcuaSecurityPolicy: string;
  protocol: Protocol;
  secretReference: string;
};

type ValidationError = {
  field: string;
  message: string;
};

const defaultFormState: FormState = {
  acquisitionSeconds: "30",
  bacnetDeviceInstance: "1001",
  bacnetNetworkNumber: "",
  bacnetObjectReferences: "analogInput:1",
  description: "",
  enabled: false,
  endpoint: "opc.tcp://127.0.0.1:4840/ofi",
  id: "demo-opcua-connection",
  mappingReference: "mapping://demo/opcua-fill-line",
  mqttClientId: "fip-workbench-demo",
  mqttQos: "0",
  mqttTopicFilters: "spBv1.0/OFI/DDATA/Line1/#",
  mqttUseTls: true,
  name: "Demo OPC-UA connection",
  opcuaNamespaceUris: "urn:open-factory:demo",
  opcuaNodeIds: "ns=2;s=Line1.FillWeight",
  opcuaSecurityMode: "none",
  opcuaSecurityPolicy: "",
  protocol: "opcua",
  secretReference: "",
};

export function ConnectionsWorkspace({
  initialProfiles,
}: ConnectionsWorkspaceProps) {
  const [form, setForm] = useState<FormState>(defaultFormState);
  const [profiles, setProfiles] =
    useState<ProtocolConnectionProfile[]>(initialProfiles);
  const [validationErrors, setValidationErrors] = useState<ValidationError[]>([]);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitMessage, setSubmitMessage] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, ConnectionTestResult>>({});
  const [testingId, setTestingId] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function createProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);
    setSubmitMessage(null);

    const built = buildProfile(form);
    if (!built.ok) {
      setValidationErrors(built.errors);
      return;
    }

    setValidationErrors([]);
    setSaving(true);
    try {
      const createdProfile = await workbenchApi.createConnectionProfile(built.profile);
      setProfiles((current) => upsertProfile(current, createdProfile));
      setSubmitMessage(
        `Created ${formatProtocol(createdProfile.protocol)} profile ${createdProfile.id}.`,
      );
    } catch (error) {
      setSubmitError(formatApiError(error));
    } finally {
      setSaving(false);
    }
  }

  async function testProfile(profileId: string) {
    setTestingId(profileId);
    setSubmitError(null);
    try {
      const result = await workbenchApi.testConnectionProfile(profileId);
      setTestResults((current) => ({ ...current, [profileId]: result }));
    } catch (error) {
      setSubmitError(formatApiError(error));
    } finally {
      setTestingId(null);
    }
  }

  function updateField<Key extends keyof FormState>(key: Key, value: FormState[Key]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function updateProtocol(protocol: Protocol) {
    setForm((current) => ({
      ...current,
      endpoint: defaultEndpoint(protocol),
      id: `demo-${protocol}-connection`,
      mappingReference: `mapping://demo/${protocol}-source`,
      name: `Demo ${formatProtocol(protocol)} connection`,
      protocol,
    }));
  }

  return (
    <div className="connections-workspace">
      <form
        aria-describedby="connection-form-help connection-form-status"
        className="data-card connection-form"
        onSubmit={createProfile}
      >
        <div>
          <span className="status-label">Profile definition</span>
          <h2>Define connection</h2>
          <p className="form-help" id="connection-form-help">
            Use reference IDs for credentials and certificates. The Workbench
            does not ask for raw passwords, tokens, private keys, or certificate
            bodies.
          </p>
        </div>
        <fieldset className="protocol-selector">
          <legend>Protocol</legend>
          {(["opcua", "mqtt", "bacnet"] as const).map((protocol) => (
            <label key={protocol}>
              <input
                checked={form.protocol === protocol}
                name="protocol"
                onChange={() => updateProtocol(protocol)}
                type="radio"
                value={protocol}
              />
              <span>{formatProtocol(protocol)}</span>
            </label>
          ))}
        </fieldset>
        <div className="form-grid">
          <label>
            Profile ID
            <input
              name="id"
              onChange={(event) => updateField("id", event.target.value)}
              value={form.id}
            />
          </label>
          <label>
            Display name
            <input
              name="name"
              onChange={(event) => updateField("name", event.target.value)}
              value={form.name}
            />
          </label>
          <label>
            Endpoint
            <input
              name="endpoint"
              onChange={(event) => updateField("endpoint", event.target.value)}
              value={form.endpoint}
            />
          </label>
          <label>
            Mapping reference
            <input
              name="mapping_reference"
              onChange={(event) => updateField("mappingReference", event.target.value)}
              value={form.mappingReference}
            />
          </label>
          <label>
            {form.protocol === "mqtt" ? "Subscription interval seconds" : "Poll interval seconds"}
            <input
              min="1"
              name="acquisition_seconds"
              onChange={(event) => updateField("acquisitionSeconds", event.target.value)}
              type="number"
              value={form.acquisitionSeconds}
            />
          </label>
          <label className="checkbox-field">
            <input
              checked={form.enabled}
              name="enabled"
              onChange={(event) => updateField("enabled", event.target.checked)}
              type="checkbox"
            />
            <span>Enabled for read-only diagnostics</span>
          </label>
        </div>
        <label>
          Description
          <textarea
            name="description"
            onChange={(event) => updateField("description", event.target.value)}
            rows={2}
            value={form.description}
          />
        </label>
        <ProtocolFields form={form} updateField={updateField} />
        <div className="decision-note">
          Creating or testing a profile does not start ingestion and does not
          write to PLC, DCS, SCADA, MQTT, BACnet, QMS, MES, or equipment systems.
        </div>
        <div className="review-actions">
          <button disabled={saving} type="submit">
            {saving ? "Creating..." : "Create profile"}
          </button>
        </div>
        <div className="submit-status" id="connection-form-status" role="status">
          {submitMessage ?? "Ready to create a disabled or enabled read-only profile."}
        </div>
        {validationErrors.length > 0 ? (
          <div className="state-panel missing-data-panel" role="status">
            <strong>Validation errors</strong>
            {validationErrors.map((error) => (
              <span key={`${error.field}-${error.message}`}>
                {error.field}: {error.message}
              </span>
            ))}
          </div>
        ) : null}
        {submitError !== null ? (
          <div className="state-panel error-panel" role="alert">
            <strong>Connection profile action failed</strong>
            <span>{submitError}</span>
          </div>
        ) : null}
      </form>
      <section className="data-card connection-list" aria-label="Connection profiles">
        <div>
          <span className="status-label">Configured profiles</span>
          <h2>Connection profiles</h2>
        </div>
        {profiles.length === 0 ? (
          <div className="state-panel" role="status">
            <strong>No profiles configured</strong>
            <span>Create a disabled profile to rehearse the read-only test flow.</span>
          </div>
        ) : (
          <div className="connection-profile-list">
            {profiles.map((profile) => (
              <ConnectionProfileCard
                key={profile.id}
                profile={profile}
                testResult={testResults[profile.id]}
                testing={testingId === profile.id}
                onTest={() => testProfile(profile.id)}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function ProtocolFields({
  form,
  updateField,
}: {
  form: FormState;
  updateField: <Key extends keyof FormState>(key: Key, value: FormState[Key]) => void;
}) {
  if (form.protocol === "mqtt") {
    return (
      <fieldset className="protocol-fieldset">
        <legend>MQTT controls</legend>
        <div className="form-grid">
          <label>
            Client ID
            <input
              name="mqtt_client_id"
              onChange={(event) => updateField("mqttClientId", event.target.value)}
              value={form.mqttClientId}
            />
          </label>
          <label>
            Topic filters
            <textarea
              name="mqtt_topic_filters"
              onChange={(event) => updateField("mqttTopicFilters", event.target.value)}
              rows={3}
              value={form.mqttTopicFilters}
            />
          </label>
          <label>
            QoS
            <select
              name="mqtt_qos"
              onChange={(event) =>
                updateField("mqttQos", event.target.value as FormState["mqttQos"])
              }
              value={form.mqttQos}
            >
              <option value="0">0</option>
              <option value="1">1</option>
              <option value="2">2</option>
            </select>
          </label>
          <label>
            Secret reference ID
            <input
              name="mqtt_secret_reference"
              onChange={(event) => updateField("secretReference", event.target.value)}
              placeholder="vault://mqtt/demo-client"
              value={form.secretReference}
            />
          </label>
          <label className="checkbox-field">
            <input
              checked={form.mqttUseTls}
              name="mqtt_use_tls"
              onChange={(event) => updateField("mqttUseTls", event.target.checked)}
              type="checkbox"
            />
            <span>Use TLS</span>
          </label>
        </div>
      </fieldset>
    );
  }

  if (form.protocol === "bacnet") {
    return (
      <fieldset className="protocol-fieldset">
        <legend>BACnet controls</legend>
        <div className="form-grid">
          <label>
            Device instance
            <input
              min="0"
              name="bacnet_device_instance"
              onChange={(event) => updateField("bacnetDeviceInstance", event.target.value)}
              type="number"
              value={form.bacnetDeviceInstance}
            />
          </label>
          <label>
            Object references
            <textarea
              name="bacnet_object_references"
              onChange={(event) => updateField("bacnetObjectReferences", event.target.value)}
              rows={3}
              value={form.bacnetObjectReferences}
            />
          </label>
          <label>
            Network number
            <input
              min="0"
              name="bacnet_network_number"
              onChange={(event) => updateField("bacnetNetworkNumber", event.target.value)}
              type="number"
              value={form.bacnetNetworkNumber}
            />
          </label>
        </div>
      </fieldset>
    );
  }

  return (
    <fieldset className="protocol-fieldset">
      <legend>OPC-UA controls</legend>
      <div className="form-grid">
        <label>
          Node IDs
          <textarea
            name="opcua_node_ids"
            onChange={(event) => updateField("opcuaNodeIds", event.target.value)}
            rows={3}
            value={form.opcuaNodeIds}
          />
        </label>
        <label>
          Namespace URIs
          <textarea
            name="opcua_namespace_uris"
            onChange={(event) => updateField("opcuaNamespaceUris", event.target.value)}
            rows={3}
            value={form.opcuaNamespaceUris}
          />
        </label>
        <label>
          Security mode
          <select
            name="opcua_security_mode"
            onChange={(event) =>
              updateField(
                "opcuaSecurityMode",
                event.target.value as FormState["opcuaSecurityMode"],
              )
            }
            value={form.opcuaSecurityMode}
          >
            <option value="none">None</option>
            <option value="sign">Sign</option>
            <option value="sign_and_encrypt">Sign and encrypt</option>
          </select>
        </label>
        <label>
          Security policy
          <input
            name="opcua_security_policy"
            onChange={(event) => updateField("opcuaSecurityPolicy", event.target.value)}
            placeholder="Basic256Sha256"
            value={form.opcuaSecurityPolicy}
          />
        </label>
        <label>
          Secret reference ID
          <input
            name="opcua_secret_reference"
            onChange={(event) => updateField("secretReference", event.target.value)}
            placeholder="vault://opcua/demo-user"
            value={form.secretReference}
          />
        </label>
      </div>
    </fieldset>
  );
}

function ConnectionProfileCard({
  onTest,
  profile,
  testResult,
  testing,
}: {
  onTest: () => void;
  profile: ProtocolConnectionProfile;
  testResult?: ConnectionTestResult;
  testing: boolean;
}) {
  return (
    <article className="connection-profile-card">
      <div className="connection-profile-heading">
        <div>
          <span className="status-label">{formatProtocol(profile.protocol)}</span>
          <h3>{profile.name}</h3>
        </div>
        <StatusBadge
          tone={profile.enabled ? healthTone(profile.health_state) : "draft"}
          value={profile.enabled ? profile.health_state : "disabled"}
        />
      </div>
      <dl className="connection-profile-meta">
        <div>
          <dt>Endpoint</dt>
          <dd>{profile.endpoint}</dd>
        </div>
        <div>
          <dt>Mapping</dt>
          <dd>{profile.mapping_reference}</dd>
        </div>
        <div>
          <dt>State</dt>
          <dd>{profile.enabled ? "Enabled for read-only diagnostics" : "Disabled"}</dd>
        </div>
        <div>
          <dt>Secret handling</dt>
          <dd>{hasConfiguredReference(profile) ? "Reference configured" : "No secret reference"}</dd>
        </div>
      </dl>
      <button
        className="secondary-action"
        disabled={testing}
        onClick={onTest}
        type="button"
      >
        {testing ? "Testing..." : "Test connection"}
      </button>
      {testResult ? (
        <div className="connection-test-result" role="status">
          <strong>Last test result: {testResult.status}</strong>
          <span>{testResult.message}</span>
          <span>Checked: {formatTimestamp(testResult.checked_at)}</span>
          <span>Duration: {testResult.duration_ms} ms</span>
        </div>
      ) : (
        <div className="connection-test-result connection-test-result-muted">
          <strong>Last test result: Not run</strong>
          <span>Use Test connection for a read-only diagnostic check.</span>
        </div>
      )}
    </article>
  );
}

function buildProfile(
  form: FormState,
): { ok: true; profile: ProtocolConnectionProfile } | { errors: ValidationError[]; ok: false } {
  const errors: ValidationError[] = [];
  const profileId = form.id.trim();
  const name = form.name.trim();
  const endpoint = form.endpoint.trim();
  const mappingReference = form.mappingReference.trim();
  const acquisitionSeconds = Number(form.acquisitionSeconds);

  requireValue(errors, "Profile ID", profileId);
  requireValue(errors, "Display name", name);
  requireValue(errors, "Endpoint", endpoint);
  requireValue(errors, "Mapping reference", mappingReference);
  if (!Number.isFinite(acquisitionSeconds) || acquisitionSeconds <= 0) {
    errors.push({
      field: "Acquisition interval",
      message: "Enter a positive number of seconds.",
    });
  }

  const now = new Date().toISOString();
  const profile: ProtocolConnectionProfile = {
    acquisition:
      form.protocol === "mqtt"
        ? { mode: "subscribe", subscription_interval_seconds: acquisitionSeconds }
        : { mode: "poll", poll_interval_seconds: acquisitionSeconds },
    created_at: now,
    description: optionalString(form.description),
    enabled: form.enabled,
    endpoint,
    health_state: form.enabled ? "unknown" : "disabled",
    id: profileId,
    mapping_reference: mappingReference,
    name,
    protocol: form.protocol,
    updated_at: now,
  };

  if (form.protocol === "mqtt") {
    const topicFilters = splitList(form.mqttTopicFilters);
    requireValue(errors, "MQTT client ID", form.mqttClientId.trim());
    requireList(errors, "MQTT topic filters", topicFilters);
    profile.mqtt = {
      auth_secret_ref: buildSecretReference(form.secretReference),
      client_id: form.mqttClientId.trim(),
      qos: Number(form.mqttQos) as 0 | 1 | 2,
      topic_filters: topicFilters,
      use_tls: form.mqttUseTls,
    };
  } else if (form.protocol === "bacnet") {
    const deviceInstance = Number(form.bacnetDeviceInstance);
    const objectReferences = splitList(form.bacnetObjectReferences);
    if (!Number.isInteger(deviceInstance) || deviceInstance < 0) {
      errors.push({
        field: "BACnet device instance",
        message: "Enter a non-negative integer.",
      });
    }
    requireList(errors, "BACnet object references", objectReferences);
    profile.bacnet = {
      device_instance: deviceInstance,
      network_number: optionalNumber(form.bacnetNetworkNumber),
      object_references: objectReferences,
    };
  } else {
    const nodeIds = splitList(form.opcuaNodeIds);
    requireList(errors, "OPC-UA node IDs", nodeIds);
    profile.opcua = {
      auth_secret_ref: buildSecretReference(form.secretReference),
      namespace_uris: splitList(form.opcuaNamespaceUris),
      node_ids: nodeIds,
      security_mode: form.opcuaSecurityMode,
      security_policy: optionalString(form.opcuaSecurityPolicy),
    };
  }

  if (errors.length > 0) {
    return { errors, ok: false };
  }
  return { ok: true, profile: stripUndefined(profile) };
}

function requireValue(errors: ValidationError[], field: string, value: string) {
  if (value.length === 0) {
    errors.push({ field, message: "Required." });
  }
}

function requireList(errors: ValidationError[], field: string, value: string[]) {
  if (value.length === 0) {
    errors.push({ field, message: "Enter at least one value." });
  }
}

function splitList(value: string): string[] {
  return value
    .split(/[\n,]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function optionalString(value: string): string | undefined {
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : undefined;
}

function optionalNumber(value: string): number | undefined {
  const trimmed = value.trim();
  if (trimmed.length === 0) {
    return undefined;
  }
  const parsed = Number(trimmed);
  return Number.isFinite(parsed) ? parsed : undefined;
}

function buildSecretReference(value: string) {
  const ref = optionalString(value);
  return ref ? { purpose: "username_password" as const, ref } : undefined;
}

function upsertProfile(
  profiles: ProtocolConnectionProfile[],
  profile: ProtocolConnectionProfile,
): ProtocolConnectionProfile[] {
  const withoutProfile = profiles.filter((item) => item.id !== profile.id);
  return [profile, ...withoutProfile];
}

function stripUndefined(profile: ProtocolConnectionProfile): ProtocolConnectionProfile {
  return JSON.parse(JSON.stringify(profile)) as ProtocolConnectionProfile;
}

function defaultEndpoint(protocol: Protocol): string {
  if (protocol === "mqtt") {
    return "mqtt://127.0.0.1:1883";
  }
  if (protocol === "bacnet") {
    return "bacnet://192.168.1.10";
  }
  return "opc.tcp://127.0.0.1:4840/ofi";
}

function formatProtocol(protocol: Protocol | string): string {
  if (protocol === "opcua") {
    return "OPC-UA";
  }
  if (protocol === "mqtt") {
    return "MQTT";
  }
  if (protocol === "bacnet") {
    return "BACnet";
  }
  return protocol;
}

function formatTimestamp(value: string): string {
  return value.replace("T", " ").replace("Z", " UTC");
}

function healthTone(state: ProtocolConnectionProfile["health_state"]) {
  if (state === "healthy") {
    return "success";
  }
  if (state === "failed") {
    return "danger";
  }
  if (state === "degraded") {
    return "warning";
  }
  if (state === "disabled") {
    return "draft";
  }
  return "neutral";
}

function hasConfiguredReference(profile: ProtocolConnectionProfile): boolean {
  return Boolean(
    profile.opcua?.auth_secret_ref?.configured ??
      profile.mqtt?.auth_secret_ref?.configured,
  );
}
