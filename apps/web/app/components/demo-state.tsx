import type { ReactNode } from "react";

import type { HealthResponse } from "../../lib/api-client";
import { getApiBaseUrl } from "../../lib/api-client";

type ApiErrorPanelProps = {
  apiBaseUrl?: string;
  message: string;
};

type ApiConnectionBannerProps = {
  apiBaseUrl?: string;
  health?: HealthResponse;
};

type EmptyStateProps = {
  nextStep?: string;
  title: string;
  text: string;
};

type LoadingStateProps = {
  title?: string;
};

type MissingDataPanelProps = {
  nextStep: string;
  title: string;
  text: ReactNode;
};

type StatusBadgeProps = {
  label?: string;
  tone?:
    | "neutral"
    | "success"
    | "warning"
    | "danger"
    | "info"
    | "draft";
  value: string;
};

export function ApiConnectionBanner({
  apiBaseUrl = getApiBaseUrl(),
  health,
}: ApiConnectionBannerProps) {
  return (
    <section className="api-connection-banner" aria-label="Local API connection state">
      <div>
        <strong>Local API connected</strong>
        <span>
          Workbench data is coming from the configured FIP API target for the
          external-source runtime.
        </span>
      </div>
      <dl className="api-connection-details">
        <div>
          <dt>API target</dt>
          <dd>{apiBaseUrl}</dd>
        </div>
        <div>
          <dt>Health</dt>
          <dd>{health?.status ?? "Not checked"}</dd>
        </div>
        <div>
          <dt>Source</dt>
          <dd>{health?.source_mode ?? "External source expected"}</dd>
        </div>
        <div>
          <dt>Connector mode</dt>
          <dd>{health?.connector_mode ?? "Read-only runtime expected"}</dd>
        </div>
      </dl>
    </section>
  );
}

export function ApiErrorPanel({
  apiBaseUrl = getApiBaseUrl(),
  message,
}: ApiErrorPanelProps) {
  return (
    <div className="state-panel error-panel" role="alert">
      <strong>API connection issue</strong>
      <span>
        The Workbench could not reach the local FIP API at <code>{apiBaseUrl}</code>.
      </span>
      <span>
        Start Demo-Factory, then start the FIP Docker Compose stack. Check{" "}
        <code>curl http://localhost:8000/health</code>, then refresh this page.
        If the API is using a different port, restart the Workbench with{" "}
        <code>NEXT_PUBLIC_API_BASE_URL</code> set to that target.
      </span>
      <span>Details: {message}</span>
    </div>
  );
}

export function EmptyState({ nextStep, title, text }: EmptyStateProps) {
  return (
    <div className="state-panel" role="status">
      <strong>{title}</strong>
      <span>{text}</span>
      {nextStep ? <span>Next step: {nextStep}</span> : null}
    </div>
  );
}

export function MissingDataPanel({ nextStep, text, title }: MissingDataPanelProps) {
  return (
    <div className="state-panel missing-data-panel" role="status">
      <strong>{title}</strong>
      <span>{text}</span>
      <span>Next step: {nextStep}</span>
    </div>
  );
}

export function LoadingState({ title = "Loading local demo data" }: LoadingStateProps) {
  return (
    <section className="content-panel loading-panel" aria-busy="true">
      <div className="state-panel" role="status">
        <strong>{title}</strong>
        <span>Connecting to the local FIP API runtime.</span>
      </div>
    </section>
  );
}

export function StatusBadge({
  label,
  tone = "neutral",
  value,
}: StatusBadgeProps) {
  return (
    <span className={`status-badge status-badge-${tone}`}>
      {label ? <span className="status-badge-label">{label}</span> : null}
      <span>{formatBadgeValue(value)}</span>
    </span>
  );
}

function formatBadgeValue(value: string): string {
  return value.replaceAll("_", " ");
}
