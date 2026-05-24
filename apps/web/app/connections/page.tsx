import { ApiErrorPanel, DemoDataBadge } from "../components/demo-state";
import {
  type ProtocolConnectionProfile,
  formatApiError,
  getApiBaseUrl,
  workbenchApi,
} from "../../lib/api-client";
import { ConnectionsWorkspace } from "./connections-workspace";

export const dynamic = "force-dynamic";

export default async function ConnectionsPage() {
  const result = await loadConnectionProfiles();

  return (
    <section className="content-panel connections-page">
      <DemoDataBadge label="Read-only connection management" />
      <div className="decision-note">
        Test connection only checks profile reachability and validation through
        the local API. It does not start ingestion, write tags, publish commands,
        or perform industrial writeback.
      </div>
      {!result.ok ? <ApiErrorPanel message={result.message} /> : null}
      {result.ok ? <ConnectionsWorkspace initialProfiles={result.profiles} /> : null}
      <div className="api-panel">
        <p>
          Configured API target: <code>{getApiBaseUrl()}</code>
        </p>
      </div>
    </section>
  );
}

async function loadConnectionProfiles() {
  try {
    const profiles = await workbenchApi.listConnectionProfiles();
    return { ok: true as const, profiles };
  } catch (error) {
    return {
      message: formatApiError(error),
      ok: false as const,
      profiles: [] satisfies ProtocolConnectionProfile[],
    };
  }
}
