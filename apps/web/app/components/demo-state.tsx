import type { ReactNode } from "react";

import type { HealthResponse } from "../../lib/api-client";
import { getApiBaseUrl } from "../../lib/api-client";
import { productCopy } from "../../lib/product-copy";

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
    <section className="api-connection-banner" aria-label="Integration connection state">
      <div>
        <strong>Integration details</strong>
        <span>
          Operational views are reading from the configured manufacturing data
          service. Technical endpoint details are shown here for integration
          support.
        </span>
      </div>
      <dl className="api-connection-details">
        <div>
          <dt>{productCopy.integrationEndpointLabel}</dt>
          <dd>{apiBaseUrl}</dd>
        </div>
        <div>
          <dt>Data health</dt>
          <dd>{health?.status ?? "Not checked"}</dd>
        </div>
        <div>
          <dt>Data source</dt>
          <dd>{productCopy.dataSourceLabel}</dd>
        </div>
        <div>
          <dt>Writeback policy</dt>
          <dd>{productCopy.writebackPolicyDetail}</dd>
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
        The Workbench could not reach the configured manufacturing data service.
      </span>
      <span>
        Verify the validation data source, service health, and integration
        endpoint configuration, then refresh this page.
      </span>
      <span>
        Integration endpoint: <code>{apiBaseUrl}</code>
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

export function LoadingState({ title = "Loading operational data" }: LoadingStateProps) {
  return (
    <section className="content-panel loading-panel" aria-busy="true">
      <div className="state-panel" role="status">
        <strong>{title}</strong>
        <span>Connecting to the configured manufacturing data service.</span>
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
