import { ApiErrorPanel } from "../components/demo-state";
import {
  type ProtocolConnectionProfile,
  formatApiError,
  workbenchApi,
} from "../../lib/api-client";
import { ConnectionsWorkspace } from "./connections-workspace";

export const dynamic = "force-dynamic";

export default async function ConnectionsPage() {
  const result = await loadConnectionProfiles();

  return (
    <section className="protocol-operations-page connections-page">
      {!result.ok ? <ApiErrorPanel message={result.message} /> : null}
      {result.ok ? <ConnectionsWorkspace initialProfiles={result.profiles} /> : null}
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
