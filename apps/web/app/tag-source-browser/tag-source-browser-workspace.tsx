"use client";

import { useEffect, useMemo, useState } from "react";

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
type GroupMode = "source" | "connection" | "asset" | "factoryEvent" | "flat";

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
  id: string;
  title: string;
  eyebrow: string;
  subtitle: string;
  context: string | null;
  entries: SourceEntry[];
};

type SourceSummary = {
  disabledCount: number;
  entriesCount: number;
  eventContextCount: number;
  goodQualityCount: number;
  mappedCount: number;
  nonGoodQualityCount: number;
  protocolNames: string[];
  uniqueSourceCount: number;
  unmappedCount: number;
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
const groupModes: Array<{ label: string; value: GroupMode }> = [
  { label: "Source", value: "source" },
  { label: "Connection", value: "connection" },
  { label: "Asset", value: "asset" },
  { label: "FactoryEvent", value: "factoryEvent" },
  { label: "Flat list", value: "flat" },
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
  const [groupMode, setGroupMode] = useState<GroupMode>("source");
  const [selectedEntry, setSelectedEntry] = useState<SourceEntry | null>(null);

  useEffect(() => {
    if (selectedEntry === null) {
      return undefined;
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setSelectedEntry(null);
      }
    }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [selectedEntry]);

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
  const summary = useMemo(() => computeSummary(visibleEntries), [visibleEntries]);
  const activeFilters = useMemo(
    () =>
      buildActiveFilters({
        areaFilter,
        areaOptions,
        assetFilter,
        assetOptions,
        mappingStateFilter,
        protocolFilter,
        qualityStatusFilter,
        query,
      }),
    [
      areaFilter,
      areaOptions,
      assetFilter,
      assetOptions,
      mappingStateFilter,
      protocolFilter,
      qualityStatusFilter,
      query,
    ],
  );
  const groups = useMemo(() => {
    if (groupMode === "source") {
      return groupBySource(visibleEntries);
    }
    if (groupMode === "connection") {
      return groupByConnection(visibleEntries);
    }
    if (groupMode === "asset") {
      return groupByAsset(visibleEntries);
    }
    if (groupMode === "factoryEvent") {
      return groupByFactoryEvent(visibleEntries);
    }
    return [];
  }, [groupMode, visibleEntries]);

  const loadErrors = [
    profilesError,
    processSignalsError,
    equipmentError,
    areasError,
    eventsError,
  ].filter((error): error is string => error !== null);

  function resetFilters() {
    setProtocolFilter("all");
    setMappingStateFilter("all");
    setAreaFilter("all");
    setAssetFilter("all");
    setQualityStatusFilter("all");
    setQuery("");
  }

  return (
    <div className="tag-source-browser-workspace">
      <header className="page-heading">
        <div>
          <span className="status-label">Protocol Operations</span>
          <h1>Tag/Source Browser</h1>
        </div>
      </header>

      <section className="source-browser-toolbar" aria-labelledby="source-browser-filters-title">
        <div className="source-browser-toolbar-heading">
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

        <div className="source-filter-toolbar">
          <label className="search-field source-search-field">
            <span>Search</span>
            <input
              aria-label="Search source entries"
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search tags, topics, objects, connections..."
              type="search"
              value={query}
            />
          </label>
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
            <span>Mapping</span>
            <select
              aria-label="Filter by mapping status"
              onChange={(event) =>
                setMappingStateFilter(event.target.value as (typeof mappingStates)[number])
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
        </div>

        <ActiveFilterChips
          activeFilters={activeFilters}
          onClearAll={resetFilters}
          onRemove={(key) => {
            if (key === "query") {
              setQuery("");
            } else if (key === "protocol") {
              setProtocolFilter("all");
            } else if (key === "mapping") {
              setMappingStateFilter("all");
            } else if (key === "quality") {
              setQualityStatusFilter("all");
            } else if (key === "area") {
              setAreaFilter("all");
            } else if (key === "asset") {
              setAssetFilter("all");
            }
          }}
        />
      </section>

      <section className="data-card source-results-card" aria-labelledby="source-browser-results-title">
        <div className="section-heading source-results-heading">
          <div>
            <span className="status-label">Grouped source inventory</span>
            <h2 id="source-browser-results-title">Source Entries</h2>
          </div>
        </div>

        <SummaryStrip summary={summary} />

        <div className="source-group-mode" aria-label="Grouped by">
          <span>Grouped by:</span>
          <div className="segmented-control" role="group" aria-label="Choose source grouping">
            {groupModes.map((mode) => (
              <button
                aria-pressed={groupMode === mode.value}
                className={groupMode === mode.value ? "active" : ""}
                key={mode.value}
                onClick={() => setGroupMode(mode.value)}
                type="button"
              >
                {mode.label}
              </button>
            ))}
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
            <strong>No sources match the current filters.</strong>
            <span>Adjust protocol, mapping status, area, asset, quality, or search text.</span>
            <button className="secondary-action" onClick={resetFilters} type="button">
              Reset filters
            </button>
          </div>
        ) : groupMode === "flat" ? (
          <div className="table-wrap source-results-table-wrap">
            <SourceEntryTable
              apiBaseUrl={apiBaseUrl}
              entries={visibleEntries}
              mode="flat"
              onSelectEntry={setSelectedEntry}
            />
          </div>
        ) : groups.length === 0 ? (
          <div className="empty-state">
            <strong>No source groups are available.</strong>
            <span>Reset filters or switch to Flat list.</span>
            <button className="secondary-action" onClick={resetFilters} type="button">
              Reset filters
            </button>
          </div>
        ) : (
          <div className="source-accordion-list">
            {groups.map((group) => (
              <SourceGroupDisclosure
                apiBaseUrl={apiBaseUrl}
                group={group}
                groupMode={groupMode}
                key={group.id}
                onSelectEntry={setSelectedEntry}
              />
            ))}
          </div>
        )}
      </section>

      {selectedEntry ? (
        <SourceDetailsDrawer
          apiBaseUrl={apiBaseUrl}
          entry={selectedEntry}
          onClose={() => setSelectedEntry(null)}
        />
      ) : null}
    </div>
  );
}

function ActiveFilterChips({
  activeFilters,
  onClearAll,
  onRemove,
}: {
  activeFilters: Array<{ key: string; label: string }>;
  onClearAll: () => void;
  onRemove: (key: string) => void;
}) {
  if (activeFilters.length === 0) {
    return null;
  }
  return (
    <div className="active-filter-row" aria-label="Active filters">
      <span>Filters:</span>
      {activeFilters.map((filter) => (
        <button
          className="filter-chip"
          key={filter.key}
          onClick={() => onRemove(filter.key)}
          type="button"
        >
          {filter.label}
          <span aria-hidden="true">x</span>
        </button>
      ))}
      <button className="clear-filters-button" onClick={onClearAll} type="button">
        Reset filters
      </button>
    </div>
  );
}

function SummaryStrip({ summary }: { summary: SourceSummary }) {
  const items = [
    `${summary.entriesCount} ${pluralize("entry", summary.entriesCount)}`,
    `${summary.uniqueSourceCount} unique ${pluralize("source", summary.uniqueSourceCount)}`,
    `${summary.mappedCount} mapped`,
    summary.unmappedCount > 0 ? `${summary.unmappedCount} unmapped` : null,
    summary.disabledCount > 0 ? `${summary.disabledCount} disabled` : null,
    `${summary.goodQualityCount} good quality`,
    summary.nonGoodQualityCount > 0 ? `${summary.nonGoodQualityCount} non-good quality` : null,
    summary.protocolNames.length > 0 ? summary.protocolNames.join(", ") : "No protocols",
    summary.eventContextCount > 0 ? `${summary.eventContextCount} with FactoryEvent context` : null,
  ].filter((item): item is string => item !== null);

  return (
    <div className="source-summary-strip" aria-label="Filtered source summary">
      {items.map((item) => (
        <span key={item}>{item}</span>
      ))}
    </div>
  );
}

function SourceGroupDisclosure({
  apiBaseUrl,
  group,
  groupMode,
  onSelectEntry,
}: {
  apiBaseUrl: string;
  group: SourceGroup;
  groupMode: GroupMode;
  onSelectEntry: (entry: SourceEntry) => void;
}) {
  const rollups = getRollups(group.entries);
  return (
    <details className="source-result-group">
      <summary>
        <div className="source-group-summary-main">
          <span className="source-group-eyebrow">{group.eyebrow}</span>
          <strong>{group.title}</strong>
          <span>{group.subtitle}</span>
          {group.context ? <span>{group.context}</span> : null}
        </div>
        <div className="source-group-rollups">
          <span>{rollups.entriesCount} entries</span>
          <span>{rollups.mappedCount} mapped</span>
          {rollups.unmappedCount > 0 ? <span>{rollups.unmappedCount} unmapped</span> : null}
          {rollups.disabledCount > 0 ? <span>{rollups.disabledCount} disabled</span> : null}
          <span>{rollups.goodQualityCount} good quality</span>
        </div>
      </summary>
      <div className="table-wrap source-results-table-wrap">
        <SourceEntryTable
          apiBaseUrl={apiBaseUrl}
          entries={group.entries}
          groupMode={groupMode}
          mode="group"
          onSelectEntry={onSelectEntry}
        />
      </div>
    </details>
  );
}

function SourceEntryTable({
  apiBaseUrl,
  entries,
  groupMode,
  mode,
  onSelectEntry,
}: {
  apiBaseUrl: string;
  entries: SourceEntry[];
  groupMode?: GroupMode;
  mode: "flat" | "group";
  onSelectEntry: (entry: SourceEntry) => void;
}) {
  const showFactoryEvent = mode === "flat" || groupMode === "connection" || groupMode === "asset";
  const showAssetArea = mode === "flat" || groupMode === "connection" || groupMode === "factoryEvent";
  const showProtocol = mode === "flat" || groupMode === "asset" || groupMode === "factoryEvent";
  const showConnection = mode === "flat" || groupMode !== "connection";
  const showSource = mode === "flat" || groupMode !== "source";
  const showSourcePath = mode === "group" && groupMode === "source";

  return (
    <table className="connection-table source-browser-table compact-source-table">
      <thead>
        <tr>
          {showSource ? <th>Source/tag</th> : null}
          {showProtocol ? <th>Protocol</th> : null}
          {showConnection ? <th>Connection/Profile</th> : null}
          <th>Mapping state</th>
          <th>Quality/status</th>
          {showAssetArea ? <th>Asset/area</th> : null}
          {showSourcePath ? <th>Source URI/path</th> : null}
          {showFactoryEvent ? <th>FactoryEvent context</th> : null}
        </tr>
      </thead>
      <tbody>
        {entries.map((entry) => (
          <tr
            className="source-entry-row"
            key={`${entry.connectionId}-${entry.sourceReference}-${entry.mappingReference}`}
            onClick={() => onSelectEntry(entry)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onSelectEntry(entry);
              }
            }}
            tabIndex={0}
          >
            {showSource ? (
              <td>
                <strong>{entry.sourceReference}</strong>
                <span>{entry.sourceType}</span>
              </td>
            ) : null}
            {showProtocol ? <td>{formatProtocol(entry.protocol)}</td> : null}
            {showConnection ? (
              <td>
                <strong>{entry.connectionName}</strong>
                <span>{entry.connectionId}</span>
              </td>
            ) : null}
            <td>
              <StatusBadge tone={mappingStateTone(entry.mappingState)} value={entry.mappingState} />
            </td>
            <td>
              <StatusBadge tone={qualityStatusTone(entry)} value={displayQualityStatus(entry)} />
            </td>
            {showAssetArea ? (
              <td>
                <strong>{entry.equipmentName}</strong>
                <span>{entry.areaName}</span>
              </td>
            ) : null}
            {showSourcePath ? <td>{entry.mappingReference}</td> : null}
            {showFactoryEvent ? <td>{renderFactoryEventContext(entry, apiBaseUrl)}</td> : null}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function SourceDetailsDrawer({
  apiBaseUrl,
  entry,
  onClose,
}: {
  apiBaseUrl: string;
  entry: SourceEntry;
  onClose: () => void;
}) {
  const eventId = entry.event?.event_id ?? "No FactoryEvent observed";
  return (
    <div className="source-drawer-backdrop" role="presentation">
      <aside
        aria-labelledby="source-details-title"
        aria-modal="true"
        className="source-details-drawer"
        role="dialog"
      >
        <div className="modal-header">
          <div>
            <span className="status-label">Read-only diagnostics</span>
            <h2 id="source-details-title">Source Details</h2>
          </div>
          <button
            aria-label="Close source details"
            className="icon-action modal-close"
            onClick={onClose}
            type="button"
          >
            x
          </button>
        </div>
        <dl className="source-detail-list">
          <SourceDetail label="Source/tag" value={entry.sourceReference} />
          <SourceDetail label="Protocol" value={formatProtocol(entry.protocol)} />
          <SourceDetail label="Source type" value={entry.sourceType} />
          <SourceDetail label="Connection/profile" value={`${entry.connectionName} (${entry.connectionId})`} />
          <SourceDetail label="Mapping state" value={formatEnum(entry.mappingState)} />
          <SourceDetail label="Quality/status" value={formatEnum(displayQualityStatus(entry))} />
          <SourceDetail label="Asset" value={entry.equipmentName} />
          <SourceDetail label="Area" value={entry.areaName} />
          <SourceDetail label="FactoryEvent type/name" value={entry.event?.event_type ?? "Unavailable"} />
          <SourceDetail label="FactoryEvent ID/context" value={eventId} />
          <SourceDetail label="Source URI/path" value={entry.mappingReference} />
          <SourceDetail label="Raw identifier" value={entry.sourceReference} />
        </dl>
        {entry.event ? (
          <a
            className="context-link source-details-link"
            href={`${apiBaseUrl}/events/${encodeURIComponent(entry.event.event_id)}`}
          >
            Open FactoryEvent {entry.event.event_id}
          </a>
        ) : null}
        <div className="source-detail-actions">
          <CopyButton label="Copy source/tag" value={entry.sourceReference} />
          <CopyButton label="Copy source URI/path" value={entry.mappingReference} />
          {entry.event ? <CopyButton label="Copy FactoryEvent ID/context" value={entry.event.event_id} /> : null}
        </div>
      </aside>
    </div>
  );
}

function SourceDetail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function CopyButton({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false);
  async function copyValue() {
    await navigator.clipboard.writeText(value);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }
  return (
    <button className="secondary-action" onClick={copyValue} type="button">
      {copied ? "Copied" : label}
    </button>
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

function buildActiveFilters({
  areaFilter,
  areaOptions,
  assetFilter,
  assetOptions,
  mappingStateFilter,
  protocolFilter,
  qualityStatusFilter,
  query,
}: {
  areaFilter: string;
  areaOptions: Array<{ id: string; name: string }>;
  assetFilter: string;
  assetOptions: Array<{ id: string; name: string }>;
  mappingStateFilter: (typeof mappingStates)[number];
  protocolFilter: (typeof protocols)[number];
  qualityStatusFilter: QualityStatusFilter;
  query: string;
}) {
  const filters: Array<{ key: string; label: string }> = [];
  if (query.trim().length > 0) {
    filters.push({ key: "query", label: `Search = ${query.trim()}` });
  }
  if (protocolFilter !== "all") {
    filters.push({ key: "protocol", label: `Protocol = ${formatProtocol(protocolFilter)}` });
  }
  if (mappingStateFilter !== "all") {
    filters.push({ key: "mapping", label: `Mapping = ${formatEnum(mappingStateFilter)}` });
  }
  if (qualityStatusFilter !== "all") {
    filters.push({ key: "quality", label: `Quality = ${formatEnum(qualityStatusFilter)}` });
  }
  if (areaFilter !== "all") {
    filters.push({
      key: "area",
      label: `Area = ${areaOptions.find((area) => area.id === areaFilter)?.name ?? areaFilter}`,
    });
  }
  if (assetFilter !== "all") {
    filters.push({
      key: "asset",
      label: `Asset = ${assetOptions.find((asset) => asset.id === assetFilter)?.name ?? assetFilter}`,
    });
  }
  return filters;
}

function computeSummary(entries: SourceEntry[]): SourceSummary {
  const rollups = getRollups(entries);
  return {
    disabledCount: rollups.disabledCount,
    entriesCount: entries.length,
    eventContextCount: entries.filter((entry) => entry.event !== null).length,
    goodQualityCount: rollups.goodQualityCount,
    mappedCount: rollups.mappedCount,
    nonGoodQualityCount: entries.filter((entry) => displayQualityStatus(entry) !== "good").length,
    protocolNames: Array.from(new Set(entries.map((entry) => formatProtocol(entry.protocol)))).sort(),
    uniqueSourceCount: new Set(entries.map(getSourceKey)).size,
    unmappedCount: rollups.unmappedCount,
  };
}

function getRollups(entries: SourceEntry[]) {
  return {
    disabledCount: entries.filter((entry) => entry.mappingState === "disabled").length,
    entriesCount: entries.length,
    goodQualityCount: entries.filter((entry) => displayQualityStatus(entry) === "good").length,
    mappedCount: entries.filter((entry) => entry.mappingState === "mapped").length,
    unmappedCount: entries.filter((entry) => entry.mappingState === "unmapped").length,
  };
}

function groupBySource(entries: SourceEntry[]): SourceGroup[] {
  return buildGroups(entries, getSourceKey, (groupEntries, key) => {
    const first = groupEntries[0];
    return {
      context: consistentFactoryEvent(groupEntries),
      eyebrow: consistentValue(groupEntries, (entry) => entry.sourceType) ?? "Mixed source types",
      id: `source-${key}`,
      subtitle: [
        consistentValue(groupEntries, (entry) => entry.equipmentName),
        consistentValue(groupEntries, (entry) => entry.areaName),
      ]
        .filter((item): item is string => Boolean(item))
        .join(" · "),
      title: first?.sourceReference ?? "Unknown source",
    };
  });
}

function groupByConnection(entries: SourceEntry[]): SourceGroup[] {
  return buildGroups(entries, getConnectionKey, (groupEntries, key) => {
    const first = groupEntries[0];
    return {
      context: null,
      eyebrow: first ? formatProtocol(first.protocol) : "Connection",
      id: `connection-${key}`,
      subtitle: `${new Set(groupEntries.map(getSourceKey)).size} unique sources`,
      title: first?.connectionName ?? "Unknown connection",
    };
  });
}

function groupByAsset(entries: SourceEntry[]): SourceGroup[] {
  return buildGroups(entries, getAssetKey, (groupEntries, key) => {
    const first = groupEntries[0];
    return {
      context: null,
      eyebrow: "Asset",
      id: `asset-${key}`,
      subtitle: first?.areaName ?? "Unmapped area",
      title: first?.equipmentName ?? "Unmapped asset",
    };
  });
}

function groupByFactoryEvent(entries: SourceEntry[]): SourceGroup[] {
  return buildGroups(entries, getFactoryEventKey, (groupEntries, key) => {
    const firstEvent = groupEntries.find((entry) => entry.event !== null)?.event ?? null;
    return {
      context: firstEvent ? `FactoryEvent: ${firstEvent.event_id}` : "FactoryEvent context unavailable",
      eyebrow: firstEvent?.event_type ?? "No FactoryEvent context",
      id: `factory-event-${key}`,
      subtitle: `${new Set(groupEntries.map(getSourceKey)).size} unique sources`,
      title: firstEvent ? "Open FactoryEvent" : "No FactoryEvent observed",
    };
  });
}

function buildGroups(
  entries: SourceEntry[],
  keyForEntry: (entry: SourceEntry) => string,
  describeGroup: (entries: SourceEntry[], key: string) => Omit<SourceGroup, "entries">,
): SourceGroup[] {
  const groups = new Map<string, SourceEntry[]>();
  for (const entry of entries) {
    const key = keyForEntry(entry);
    const existing = groups.get(key);
    if (existing) {
      existing.push(entry);
    } else {
      groups.set(key, [entry]);
    }
  }
  return Array.from(groups, ([key, groupEntries]) => ({
    ...describeGroup(groupEntries, key),
    entries: groupEntries,
  }));
}

function getSourceKey(entry: SourceEntry): string {
  return normalizeToken(`${entry.protocol}-${entry.sourceReference}`) || "unknown-source";
}

function getConnectionKey(entry: SourceEntry): string {
  return normalizeToken(`${entry.protocol}-${entry.connectionId}`) || "unknown-connection";
}

function getAssetKey(entry: SourceEntry): string {
  return normalizeToken(entry.equipmentId ?? entry.equipmentName) || "unmapped-asset";
}

function getFactoryEventKey(entry: SourceEntry): string {
  return normalizeToken(entry.event?.event_id ?? "no-factory-event") || "no-factory-event";
}

function consistentValue(entries: SourceEntry[], selectValue: (entry: SourceEntry) => string): string | null {
  const values = new Set(entries.map(selectValue).filter((value) => value.length > 0));
  if (values.size === 1) {
    return Array.from(values)[0];
  }
  return null;
}

function consistentFactoryEvent(entries: SourceEntry[]): string | null {
  const eventIds = new Set(
    entries.map((entry) => entry.event?.event_id).filter((value): value is string => Boolean(value)),
  );
  if (eventIds.size === 1) {
    return `FactoryEvent: ${Array.from(eventIds)[0]}`;
  }
  if (eventIds.size > 1) {
    return `${eventIds.size} FactoryEvents`;
  }
  return null;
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
      onClick={(event) => event.stopPropagation()}
    >
      Open FactoryEvent {entry.event.event_id}
    </a>
  );
}

function displayQualityStatus(entry: SourceEntry): SourceQuality | ConnectionHealthState {
  return entry.quality !== "unknown" ? entry.quality : entry.connectionHealth;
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

function pluralize(word: string, count: number): string {
  if (word === "entry") {
    return count === 1 ? "entry" : "entries";
  }
  return count === 1 ? word : `${word}s`;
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
