"use client";

import { useMemo, useState } from "react";

import { StatusBadge } from "../components/demo-state";
import {
  type ConnectionTestResult,
  type HealthResponse,
  type ProcessSignal,
  type Protocol,
  type ProtocolConnectionProfile,
} from "../../lib/api-client";

type ConnectionTestLoadResult =
  | { connectionId: string; result: ConnectionTestResult; error: null; ok: true }
  | { connectionId: string; result: null; error: string; ok: false };

type ProtocolDiagnosticsWorkspaceProps = {
  health: HealthResponse | null;
  healthError: string | null;
  processSignals: ProcessSignal[];
  processSignalsError: string | null;
  profiles: ProtocolConnectionProfile[];
  profilesError: string | null;
  testResults: ConnectionTestLoadResult[];
};

type DiagnosticsCard = {
  detail: string;
  label: string;
  meta: string;
  status: string;
  tone: "danger" | "draft" | "neutral" | "success" | "warning";
};

type MappingRow = {
  connectionId: string;
  connectionName: string;
  fipSignalName: string;
  mappingReference: string;
  protocol: Protocol;
  sourceReference: string;
  unit: string;
};

const protocols: Protocol[] = ["opcua", "mqtt", "bacnet"];

const demoFactoryTroubleshootingCommands = [
  "cd ~/Documents/Open\\ Factory\\ Initiative/Demo-Factory",
  "docker compose ps",
  "python -m pytest tests/test_protocol_services.py",
  "npm run build",
];

export function ProtocolDiagnosticsWorkspace({
  health,
  healthError,
  processSignals,
  processSignalsError,
  profiles,
  profilesError,
  testResults,
}: ProtocolDiagnosticsWorkspaceProps) {
  const [query, setQuery] = useState("");
  const testResultByConnection = useMemo(
    () => indexConnectionTests(testResults),
    [testResults],
  );
  const mappingRows = useMemo(
    () => buildMappingRows(profiles, processSignals),
    [processSignals, profiles],
  );
  const visibleRows = useMemo(
    () => filterMappingRows(mappingRows, query),
    [mappingRows, query],
  );
  const diagnosticsCards = useMemo(
    () =>
      buildDiagnosticsCards({
        health,
        healthError,
        processSignals,
        processSignalsError,
        profiles,
        profilesError,
        testResultByConnection,
      }),
    [
      health,
      healthError,
      processSignals,
      processSignalsError,
      profiles,
      profilesError,
      testResultByConnection,
    ],
  );

  return (
    <div className="protocol-diagnostics-workspace">
      <header className="page-heading">
        <div>
          <span className="status-label">Protocol Operations</span>
          <h1>Protocol Diagnostics</h1>
        </div>
      </header>

      <section
        aria-label="Protocol and platform health"
        className="diagnostics-card-grid"
      >
        {diagnosticsCards.map((card) => (
          <article className="diagnostics-card" key={card.label}>
            <div className="diagnostics-card-heading">
              <h2>{card.label}</h2>
              <StatusBadge tone={card.tone} value={card.status} />
            </div>
            <p>{card.detail}</p>
            <span className="diagnostics-card-meta">{card.meta}</span>
          </article>
        ))}
      </section>

      <section className="data-card" aria-labelledby="connection-diagnostics-title">
        <div className="section-heading">
          <div>
            <span className="status-label">Configured connection status</span>
            <h2 id="connection-diagnostics-title">Connection Diagnostics</h2>
          </div>
        </div>
        <div className="table-wrap">
          <table className="connection-table diagnostics-table">
            <thead>
              <tr>
                <th>Connection</th>
                <th>Protocol</th>
                <th>Configured status</th>
                <th>Last test result</th>
                <th>Last checked</th>
                <th>Error or next step</th>
              </tr>
            </thead>
            <tbody>
              {profiles.length === 0 ? (
                <tr>
                  <td colSpan={6}>
                    No configured connections were returned by the FIP API.
                  </td>
                </tr>
              ) : (
                profiles.map((profile) => {
                  const testLoad = testResultByConnection.get(profile.id);
                  const result = testLoad?.result ?? null;
                  return (
                    <tr key={profile.id}>
                      <td>
                        <strong>{profile.name}</strong>
                        <span>{profile.endpoint}</span>
                      </td>
                      <td>{formatProtocol(profile.protocol)}</td>
                      <td>
                        <StatusBadge
                          tone={profile.enabled ? healthTone(profile.health_state) : "draft"}
                          value={profile.enabled ? profile.health_state : "disabled"}
                        />
                      </td>
                      <td>
                        {result !== null ? (
                          <StatusBadge tone={testTone(result.status)} value={result.status} />
                        ) : (
                          <StatusBadge tone="warning" value="unavailable" />
                        )}
                      </td>
                      <td>{result ? formatDateTime(result.checked_at) : "Not checked"}</td>
                      <td>{connectionMessage(testLoad, result)}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="data-card" aria-labelledby="mapping-table-title">
        <div className="section-heading">
          <div>
            <span className="status-label">Protocol/tag mapping</span>
            <h2 id="mapping-table-title">Source Mapping Table</h2>
          </div>
          <label className="search-field">
            <span>Search mappings</span>
            <input
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search protocol, tag, mapping, or signal"
              type="search"
              value={query}
            />
          </label>
        </div>
        <div className="table-wrap">
          <table className="connection-table diagnostics-table">
            <thead>
              <tr>
                <th>Source/tag</th>
                <th>Protocol</th>
                <th>Connection</th>
                <th>Mapping reference</th>
                <th>FIP signal</th>
                <th>Unit</th>
              </tr>
            </thead>
            <tbody>
              {visibleRows.length === 0 ? (
                <tr>
                  <td colSpan={6}>
                    {mappingRows.length === 0
                      ? "No protocol source mappings are available yet."
                      : "No mappings match the current search."}
                  </td>
                </tr>
              ) : (
                visibleRows.map((row) => (
                  <tr
                    key={`${row.connectionId}-${row.protocol}-${row.sourceReference}`}
                  >
                    <td>{row.sourceReference}</td>
                    <td>{formatProtocol(row.protocol)}</td>
                    <td>{row.connectionName}</td>
                    <td>{row.mappingReference}</td>
                    <td>{row.fipSignalName}</td>
                    <td>{row.unit}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="state-panel troubleshooting-panel" aria-label="Local Demo-Factory validation next steps">
        <strong>Local Demo-Factory validation next steps</strong>
        <span>
          Use these commands when comparing FIP diagnostics against the local
          Demo-Factory protocol services. This page reads FIP API data only; it
          does not inspect Demo-Factory runtime state directly.
        </span>
        <ul className="command-list">
          {demoFactoryTroubleshootingCommands.map((command) => (
            <li key={command}>
              <code>{command}</code>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function indexConnectionTests(testResults: ConnectionTestLoadResult[]) {
  const index = new Map<string, ConnectionTestLoadResult>();
  for (const result of testResults) {
    index.set(result.connectionId, result);
  }
  return index;
}

function buildDiagnosticsCards({
  health,
  healthError,
  processSignals,
  processSignalsError,
  profiles,
  profilesError,
  testResultByConnection,
}: {
  health: HealthResponse | null;
  healthError: string | null;
  processSignals: ProcessSignal[];
  processSignalsError: string | null;
  profiles: ProtocolConnectionProfile[];
  profilesError: string | null;
  testResultByConnection: Map<string, ConnectionTestLoadResult>;
}): DiagnosticsCard[] {
  const protocolCards = protocols.map((protocol) =>
    buildProtocolCard(protocol, profiles, profilesError, testResultByConnection),
  );
  return [
    ...protocolCards,
    {
      detail:
        healthError ??
        (health
          ? `FastAPI health endpoint returned ${health.status}.`
          : "API health has not been loaded."),
      label: "API",
      meta: health?.connection_profiles_store
        ? `Profiles: ${health.connection_profiles_store}`
        : "Connection profile store unavailable",
      status: healthError ? "error" : health?.status ?? "unknown",
      tone: healthError ? "danger" : health?.status === "ok" ? "success" : "warning",
    },
    {
      detail:
        processSignalsError ??
        (health?.events_store
          ? `Events store configured at ${health.events_store}.`
          : "Ingestion event store is not available from health data."),
      label: "Ingestion",
      meta: `${processSignals.length} process signals available for mapping`,
      status: processSignalsError ? "error" : health?.events_store ? "configured" : "unknown",
      tone: processSignalsError ? "danger" : health?.events_store ? "success" : "warning",
    },
  ];
}

function buildProtocolCard(
  protocol: Protocol,
  profiles: ProtocolConnectionProfile[],
  profilesError: string | null,
  testResultByConnection: Map<string, ConnectionTestLoadResult>,
): DiagnosticsCard {
  if (profilesError !== null) {
    return {
      detail: profilesError,
      label: formatProtocol(protocol),
      meta: "Connection profiles unavailable",
      status: "error",
      tone: "danger",
    };
  }

  const protocolProfiles = profiles.filter((profile) => profile.protocol === protocol);
  if (protocolProfiles.length === 0) {
    return {
      detail: `No configured ${formatProtocol(protocol)} connections returned by the FIP API.`,
      label: formatProtocol(protocol),
      meta: "0 configured connections",
      status: "empty",
      tone: "neutral",
    };
  }

  const enabledCount = protocolProfiles.filter((profile) => profile.enabled).length;
  const testResults = protocolProfiles
    .map((profile) => testResultByConnection.get(profile.id)?.result ?? null)
    .filter((result): result is ConnectionTestResult => result !== null);
  const failedCount = testResults.filter((result) =>
    ["failed", "invalid"].includes(result.status),
  ).length;
  const disabledCount = testResults.filter((result) => result.status === "disabled").length;
  const healthyCount = testResults.filter((result) => result.status === "healthy").length;
  const status =
    failedCount > 0
      ? "error"
      : healthyCount > 0
        ? "healthy"
        : disabledCount === protocolProfiles.length
          ? "disabled"
          : "unknown";

  return {
    detail: `${enabledCount} enabled, ${protocolProfiles.length - enabledCount} disabled.`,
    label: formatProtocol(protocol),
    meta: `${protocolProfiles.length} configured connection${
      protocolProfiles.length === 1 ? "" : "s"
    }`,
    status,
    tone: status === "healthy" ? "success" : status === "error" ? "danger" : "warning",
  };
}

function buildMappingRows(
  profiles: ProtocolConnectionProfile[],
  processSignals: ProcessSignal[],
): MappingRow[] {
  const rows: MappingRow[] = [];
  for (const profile of profiles) {
    for (const sourceReference of sourceReferencesForProfile(profile)) {
      const signal = findMappedSignal(sourceReference, profile.mapping_reference, processSignals);
      rows.push({
        connectionId: profile.id,
        connectionName: profile.name,
        fipSignalName: signal?.name ?? "Mapping pending",
        mappingReference: profile.mapping_reference,
        protocol: profile.protocol,
        sourceReference,
        unit: signal?.unit ?? "-",
      });
    }
  }
  return rows;
}

function sourceReferencesForProfile(profile: ProtocolConnectionProfile): string[] {
  if (profile.protocol === "opcua") {
    return profile.opcua?.node_ids ?? [];
  }
  if (profile.protocol === "mqtt") {
    return profile.mqtt?.topic_filters ?? [];
  }
  return profile.bacnet?.object_references ?? [];
}

function findMappedSignal(
  sourceReference: string,
  mappingReference: string,
  processSignals: ProcessSignal[],
): ProcessSignal | undefined {
  const haystack = `${sourceReference} ${mappingReference}`.toLowerCase();
  return processSignals.find((signal) => haystack.includes(signal.signal_id.toLowerCase()));
}

function filterMappingRows(rows: MappingRow[], query: string): MappingRow[] {
  const normalizedQuery = query.trim().toLowerCase();
  if (normalizedQuery.length === 0) {
    return rows;
  }
  return rows.filter((row) =>
    [
      row.connectionName,
      row.fipSignalName,
      row.mappingReference,
      row.protocol,
      row.sourceReference,
      row.unit,
    ]
      .join(" ")
      .toLowerCase()
      .includes(normalizedQuery),
  );
}

function connectionMessage(
  testLoad: ConnectionTestLoadResult | undefined,
  result: ConnectionTestResult | null,
): string {
  if (testLoad?.error) {
    return testLoad.error;
  }
  if (result) {
    return result.message;
  }
  return "Run a read-only connection test from the FIP API.";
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

function testTone(status: ConnectionTestResult["status"]) {
  if (status === "healthy") {
    return "success";
  }
  if (status === "failed" || status === "invalid") {
    return "danger";
  }
  if (status === "disabled") {
    return "draft";
  }
  return "warning";
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}
