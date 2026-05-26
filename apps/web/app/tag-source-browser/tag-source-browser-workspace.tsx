"use client";

import { useMemo, useState } from "react";

import { StatusBadge } from "../components/demo-state";
import {
  type Area,
  type ConnectionHealthState,
  type Equipment,
  type FactoryEvent,
  type ProcessSignal,
  type Protocol,
  type ProtocolConnectionProfile,
} from "../../lib/api-client";

type TagSourceBrowserWorkspaceProps = {
  apiBaseUrl: string;
  areas: Area[];
  areasError: string | null;
  equipment: Equipment[];
  equipmentError: string | null;
  events: FactoryEvent[];
  eventsError: string | null;
  processSignals: ProcessSignal[];
  processSignalsError: string | null;
  profiles: ProtocolConnectionProfile[];
  profilesError: string | null;
};

type MappingState = "mapped" | "unmapped" | "invalid" | "disabled" | "stale";
type SourceQuality = "good" | "uncertain" | "bad" | "unknown";
type QualityStatusFilter =
  | "all"
  | SourceQuality
  | ConnectionHealthState;

type SourceEntry = {
  areaId: string | null;
  areaName: string;
  connectionHealth: ConnectionHealthState;
  connectionId: string;
  connectionName: string;
  equipmentId: string | null;
  equipmentName: string;
  event: FactoryEvent | null;
  mappingReference: string;
  mappingState: MappingState;
  protocol: Protocol;
  quality: SourceQuality;
  signal: ProcessSignal | null;
  sourceReference: string;
  sourceType: string;
};

type SourceGroup = {
  connectionId: string;
  connectionName: string;
  entries: SourceEntry[];
  protocol: Protocol;
};

const protocols: Array<"all" | Protocol> = ["all", "opcua", "mqtt", "bacnet"];
const mappingStates: Array<"all" | MappingState> = [
  "all",
  "mapped",
  "unmapped",
  "invalid",
  "disabled",
  "stale",
];
const qualityStatusOptions: QualityStatusFilter[] = [
  "all",
  "good",
  "uncertain",
  "bad",
  "healthy",
  "degraded",
  "failed",
  "unknown",
  "disabled",
];

export function TagSourceBrowserWorkspace({
  apiBaseUrl,
  areas,
  areasError,
  equipment,
  equipmentError,
  events,
  eventsError,
  processSignals,
  processSignalsError,
  profiles,
  profilesError,
}: TagSourceBrowserWorkspaceProps) {
  const [protocolFilter, setProtocolFilter] = useState<(typeof protocols)[number]>("all");
  const [mappingStateFilter, setMappingStateFilter] =
    useState<(typeof mappingStates)[number]>("all");
  const [areaFilter, setAreaFilter] = useState("all");
  const [assetFilter, setAssetFilter] = useState("all");
  const [qualityStatusFilter, setQualityStatusFilter] =
    useState<QualityStatusFilter>("all");
  const [query, setQuery] = useState("");

  const sourceEntries = useMemo(
    () => buildSourceEntries({ areas, equipment, events, processSignals, profiles }),
    [areas, equipment, events, processSignals, profiles],
  );
  const areaOptions = useMemo(() => buildAreaOptions(sourceEntries), [sourceEntries]);
  const assetOptions = useMemo(() => buildAssetOptions(sourceEntries), [sourceEntries]);
  const visibleEntries = useMemo(
    () =>
      filterSourceEntries(sourceEntries, {
        areaFilter,
        assetFilter,
        mappingStateFilter,
        protocolFilter,
        qualityStatusFilter,
        query,
      }),
    [
      areaFilter,
      assetFilter,
      mappingStateFilter,
      protocolFilter,
      qualityStatusFilter,
      query,
      sourceEntries,
    ],
  );
  const groupedEntries = useMemo(() => groupEntries(visibleEntries), [visibleEntries]);

  const loadErrors = [
    profilesError,
    processSignalsError,
    equipmentError,
    areasError,
    eventsError,
  ].filter((error): error is string => error !== null);

  return (
    <div className="tag-source-browser-workspace">
      <header className="page-heading">
        <div>
          <span className="status-label">Protocol Operations</span>
          <h1>Tag/Source Browser</h1>
        </div>
      </header>

      <section className="data-card" aria-labelledby="source-browser-filters-title">
        <div className="section-heading">
          <div>
            <span className="status-label">Read-only source inspection</span>
            <h2 id="source-browser-filters-title">Filters</h2>
          </div>
          <span className="source-browser-count">
            {visibleEntries.length} of {sourceEntries.length} sources
          </span>
        </div>

        {loadErrors.length > 0 ? (
          <div className="state-panel" role="status">
            <strong>Some source context could not be loaded.</strong>
            <span>{loadErrors.join(" ")}</span>
          </div>
        ) : null}

        <div className="source-filter-grid">
          <label className="search-field">
            <span>Protocol</span>
            <select
              aria-label="Filter by protocol"
              onChange={(event) =>
                setProtocolFilter(event.target.value as (typeof protocols)[number])
              }
              value={protocolFilter}
            >
              {protocols.map((protocol) => (
                <option key={protocol} value={protocol}>
                  {protocol === "all" ? "All protocols" : formatProtocol(protocol)}
                </option>
              ))}
            </select>
          </label>
          <label className="search-field">
            <span>Mapping status</span>
            <select
              aria-label="Filter by mapping status"
              onChange={(event) =>
                setMappingStateFilter(
                  event.target.value as (typeof mappingStates)[number],
                )
              }
              value={mappingStateFilter}
            >
              {mappingStates.map((state) => (
                <option key={state} value={state}>
                  {state === "all" ? "All mapping states" : formatEnum(state)}
                </option>
              ))}
            </select>
          </label>
          <label className="search-field">
            <span>Area</span>
            <select
              aria-label="Filter by mapped area"
              onChange={(event) => setAreaFilter(event.target.value)}
              value={areaFilter}
            >
              <option value="all">All mapped areas</option>
              {areaOptions.map((area) => (
                <option key={area.id} value={area.id}>
                  {area.name}
                </option>
              ))}
            </select>
          </label>
          <label className="search-field">
            <span>Asset</span>
            <select
              aria-label="Filter by mapped asset"
              onChange={(event) => setAssetFilter(event.target.value)}
              value={assetFilter}
            >
              <option value="all">All mapped assets</option>
              {assetOptions.map((asset) => (
                <option key={asset.id} value={asset.id}>
                  {asset.name}
                </option>
              ))}
            </select>
          </label>
          <label className="search-field">
            <span>Quality/status</span>
            <select
              aria-label="Filter by quality or status"
              onChange={(event) =>
                setQualityStatusFilter(event.target.value as QualityStatusFilter)
              }
              value={qualityStatusFilter}
            >
              {qualityStatusOptions.map((status) => (
                <option key={status} value={status}>
                  {status === "all" ? "All quality/status" : formatEnum(status)}
                </option>
              ))}
            </select>
          </label>
          <label className="search-field">
            <span>Search</span>
            <input
              aria-label="Search source entries"
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search tag, topic, object, connection, mapping, or signal"
              type="search"
              value={query}
            />
          </label>
        </div>
      </section>

      <section className="data-card" aria-labelledby="source-browser-results-title">
        <div className="section-heading">
          <div>
            <span className="status-label">Grouped by protocol and connection</span>
            <h2 id="source-browser-results-title">Source Entries</h2>
          </div>
        </div>

        {sourceEntries.length === 0 ? (
          <div className="empty-state">
            <strong>No configured source entries are available yet.</strong>
            <span>
              Add OPC-UA node IDs, MQTT topic filters, or BACnet object references
              from the Connections page.
            </span>
          </div>
        ) : visibleEntries.length === 0 ? (
          <div className="empty-state">
            <strong>No source entries match the current filters.</strong>
            <span>Adjust protocol, mapping status, area, asset, quality, or search text.</span>
          </div>
        ) : (
          <div className="source-group-list">
            {groupedEntries.map((group) => (
              <article
                className="source-group"
                key={`${group.protocol}-${group.connectionId}`}
              >
                <div className="source-group-heading">
                  <div>
                    <span className="status-label">{formatProtocol(group.protocol)}</span>
                    <h3>{group.connectionName}</h3>
                  </div>
                  <span>{group.entries.length} source entries</span>
                </div>
                <div className="table-wrap">
                  <table
                    aria-label={`Sources for ${group.connectionName}`}
                    className="connection-table source-browser-table"
                  >
                    <thead>
                      <tr>
                        <th>Source</th>
                        <th>Mapping state</th>
                        <th>Quality/status</th>
                        <th>Asset/area</th>
                        <th>FactoryEvent context</th>
                      </tr>
                    </thead>
                    <tbody>
                      {group.entries.map((entry) => (
                        <tr
                          key={`${entry.connectionId}-${entry.sourceReference}`}
                        >
                          <td>
                            <strong>{entry.sourceReference}</strong>
                            <span>
                              {entry.sourceType} · {entry.mappingReference}
                            </span>
                          </td>
                          <td>
                            <StatusBadge
                              tone={mappingStateTone(entry.mappingState)}
                              value={entry.mappingState}
                            />
                          </td>
                          <td>
                            <StatusBadge
                              tone={qualityStatusTone(entry)}
                              value={entry.quality !== "unknown" ? entry.quality : entry.connectionHealth}
                            />
                          </td>
                          <td>
                            <strong>{entry.equipmentName}</strong>
                            <span>{entry.areaName}</span>
                          </td>
                          <td>{renderFactoryEventContext(entry, apiBaseUrl)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function buildSourceEntries({
  areas,
  equipment,
  events,
  processSignals,
  profiles,
}: {
  areas: Area[];
  equipment: Equipment[];
  events: FactoryEvent[];
  processSignals: ProcessSignal[];
  profiles: ProtocolConnectionProfile[];
}): SourceEntry[] {
  const equipmentById = new Map(equipment.map((item) => [item.equipment_id, item]));
  const areaById = new Map(areas.map((area) => [area.area_id, area]));
  const entries: SourceEntry[] = [];

  for (const profile of profiles) {
    for (const sourceReference of sourceReferencesForProfile(profile)) {
      const signal = findMappedSignal(sourceReference, profile.mapping_reference, processSignals);
      const event = signal ? findLatestFactoryEvent(signal, sourceReference, events) : null;
      const asset = signal ? equipmentById.get(signal.equipment_id) ?? null : null;
      const areaId = asset?.area_id ?? event?.context.area_id ?? null;
      const area = areaId ? areaById.get(areaId) ?? null : null;
      const quality = event?.payload.quality ?? "unknown";
      const normalizedSourceReference = sourceReference.trim();

      entries.push({
        areaId,
        areaName: area?.name ?? "Unmapped area",
        connectionHealth: profile.enabled ? profile.health_state : "disabled",
        connectionId: profile.id,
        connectionName: profile.name,
        equipmentId: signal?.equipment_id ?? event?.context.asset_id ?? null,
        equipmentName: asset?.name ?? signal?.equipment_id ?? "Unmapped asset",
        event,
        mappingReference: profile.mapping_reference,
        mappingState: resolveMappingState(profile, normalizedSourceReference, signal),
        protocol: profile.protocol,
        quality,
        signal: signal ?? null,
        sourceReference: normalizedSourceReference || "Invalid empty source reference",
        sourceType: sourceTypeForProtocol(profile.protocol),
      });
    }
  }

  return entries;
}

function sourceReferencesForProfile(profile: ProtocolConnectionProfile): string[] {
  if (profile.protocol === "opcua") {
    return profile.opcua?.node_ids ?? [""];
  }
  if (profile.protocol === "mqtt") {
    return profile.mqtt?.topic_filters ?? [""];
  }
  return profile.bacnet?.object_references ?? [""];
}

function findMappedSignal(
  sourceReference: string,
  mappingReference: string,
  processSignals: ProcessSignal[],
): ProcessSignal | undefined {
  const haystack = normalizeToken(`${sourceReference} ${mappingReference}`);
  return processSignals.find((signal) => {
    const signalTokens = [
      normalizeToken(signal.signal_id),
      normalizeToken(signal.name),
    ];
    return signalTokens.some((token) => token.length > 0 && haystack.includes(token));
  });
}

function findLatestFactoryEvent(
  signal: ProcessSignal,
  sourceReference: string,
  events: FactoryEvent[],
): FactoryEvent | null {
  const normalizedSource = normalizeToken(sourceReference);
  let latest: FactoryEvent | null = null;

  for (const event of events) {
    const signalMatches = event.payload.signal_id === signal.signal_id;
    const sourceMatches = normalizeToken(
      `${event.source.system} ${event.source.adapter} ${event.source.source_event_id} ${event.payload.tag_name ?? ""}`,
    ).includes(normalizedSource);

    if (!signalMatches && !sourceMatches) {
      continue;
    }
    if (latest === null || Date.parse(event.timestamp) > Date.parse(latest.timestamp)) {
      latest = event;
    }
  }

  return latest;
}

function resolveMappingState(
  profile: ProtocolConnectionProfile,
  sourceReference: string,
  signal: ProcessSignal | undefined,
): MappingState {
  if (sourceReference.length === 0) {
    return "invalid";
  }
  if (!profile.enabled) {
    return "disabled";
  }
  if (profile.health_state === "failed" || profile.health_state === "degraded") {
    return "stale";
  }
  if (signal) {
    return "mapped";
  }
  return "unmapped";
}

function filterSourceEntries(
  entries: SourceEntry[],
  filters: {
    areaFilter: string;
    assetFilter: string;
    mappingStateFilter: (typeof mappingStates)[number];
    protocolFilter: (typeof protocols)[number];
    qualityStatusFilter: QualityStatusFilter;
    query: string;
  },
): SourceEntry[] {
  const normalizedQuery = filters.query.trim().toLowerCase();

  return entries.filter((entry) => {
    if (filters.protocolFilter !== "all" && entry.protocol !== filters.protocolFilter) {
      return false;
    }
    if (
      filters.mappingStateFilter !== "all" &&
      entry.mappingState !== filters.mappingStateFilter
    ) {
      return false;
    }
    if (filters.areaFilter !== "all" && entry.areaId !== filters.areaFilter) {
      return false;
    }
    if (filters.assetFilter !== "all" && entry.equipmentId !== filters.assetFilter) {
      return false;
    }
    if (
      filters.qualityStatusFilter !== "all" &&
      entry.quality !== filters.qualityStatusFilter &&
      entry.connectionHealth !== filters.qualityStatusFilter
    ) {
      return false;
    }
    if (normalizedQuery.length === 0) {
      return true;
    }
    return [
      entry.areaName,
      entry.connectionId,
      entry.connectionName,
      entry.equipmentName,
      entry.event?.event_id ?? "",
      entry.event?.event_type ?? "",
      entry.mappingReference,
      entry.mappingState,
      entry.protocol,
      entry.quality,
      entry.signal?.name ?? "",
      entry.signal?.signal_id ?? "",
      entry.sourceReference,
      entry.sourceType,
    ]
      .join(" ")
      .toLowerCase()
      .includes(normalizedQuery);
  });
}

function groupEntries(entries: SourceEntry[]): SourceGroup[] {
  const groups = new Map<string, SourceGroup>();
  for (const entry of entries) {
    const key = `${entry.protocol}-${entry.connectionId}`;
    const existing = groups.get(key);
    if (existing) {
      existing.entries.push(entry);
      continue;
    }
    groups.set(key, {
      connectionId: entry.connectionId,
      connectionName: entry.connectionName,
      entries: [entry],
      protocol: entry.protocol,
    });
  }
  return Array.from(groups.values());
}

function buildAreaOptions(entries: SourceEntry[]) {
  const options = new Map<string, string>();
  for (const entry of entries) {
    if (entry.areaId) {
      options.set(entry.areaId, entry.areaName);
    }
  }
  return Array.from(options, ([id, name]) => ({ id, name })).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
}

function buildAssetOptions(entries: SourceEntry[]) {
  const options = new Map<string, string>();
  for (const entry of entries) {
    if (entry.equipmentId) {
      options.set(entry.equipmentId, entry.equipmentName);
    }
  }
  return Array.from(options, ([id, name]) => ({ id, name })).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
}

function renderFactoryEventContext(entry: SourceEntry, apiBaseUrl: string) {
  if (entry.signal === null) {
    return <span>Mapping required before FactoryEvent context is available.</span>;
  }
  if (entry.event === null) {
    return (
      <span>
        Mapped to {entry.signal.name}; no normalized FactoryEvent has been observed yet.
      </span>
    );
  }
  return (
    <a
      className="context-link"
      href={`${apiBaseUrl}/events/${encodeURIComponent(entry.event.event_id)}`}
    >
      Open FactoryEvent {entry.event.event_id}
    </a>
  );
}

function normalizeToken(value: string): string {
  return value.toLowerCase().replace(/[^a-z0-9]/g, "");
}

function sourceTypeForProtocol(protocol: Protocol): string {
  if (protocol === "opcua") {
    return "OPC-UA node";
  }
  if (protocol === "mqtt") {
    return "MQTT topic";
  }
  return "BACnet object";
}

function formatProtocol(protocol: Protocol): string {
  if (protocol === "opcua") {
    return "OPC-UA";
  }
  if (protocol === "mqtt") {
    return "MQTT";
  }
  return "BACnet";
}

function formatEnum(value: string): string {
  return value.replaceAll("_", " ");
}

function mappingStateTone(state: MappingState) {
  if (state === "mapped") {
    return "success";
  }
  if (state === "invalid") {
    return "danger";
  }
  if (state === "disabled") {
    return "draft";
  }
  if (state === "stale") {
    return "warning";
  }
  return "neutral";
}

function qualityStatusTone(entry: SourceEntry) {
  if (entry.quality === "good" || entry.connectionHealth === "healthy") {
    return "success";
  }
  if (entry.quality === "bad" || entry.connectionHealth === "failed") {
    return "danger";
  }
  if (entry.quality === "uncertain" || entry.connectionHealth === "degraded") {
    return "warning";
  }
  if (entry.connectionHealth === "disabled") {
    return "draft";
  }
  return "neutral";
}
