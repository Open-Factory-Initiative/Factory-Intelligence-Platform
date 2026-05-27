import { ApiErrorPanel } from "../components/demo-state";
import {
  type ConnectionTestResult,
  type ProtocolConnectionProfile,
  formatApiError,
  workbenchApi,
} from "../../lib/api-client";
import { ProtocolDiagnosticsWorkspace } from "./protocol-diagnostics-workspace";

export const dynamic = "force-dynamic";

type LoadResult<T> =
  | { data: T; error: null; ok: true }
  | { data: null; error: string; ok: false };

type ConnectionTestLoadResult =
  | { connectionId: string; result: ConnectionTestResult; error: null; ok: true }
  | { connectionId: string; result: null; error: string; ok: false };

export default async function ProtocolDiagnosticsPage() {
  const [healthResult, profilesResult, signalsResult] = await Promise.all([
    loadData(() => workbenchApi.getHealth()),
    loadData(() => workbenchApi.listConnectionProfiles()),
    loadData(() => workbenchApi.listProcessSignals()),
  ]);

  const profiles = profilesResult.data ?? [];
  const testResults = profilesResult.ok
    ? await Promise.all(
        profiles.map(async (profile) => loadConnectionTest(profile.id)),
      )
    : [];
  const pageError =
    healthResult.error ?? profilesResult.error ?? signalsResult.error ?? null;

  return (
    <section className="protocol-operations-page protocol-diagnostics-page">
      {pageError !== null ? <ApiErrorPanel message={pageError} /> : null}
      <ProtocolDiagnosticsWorkspace
        health={healthResult.data}
        healthError={healthResult.error}
        processSignals={signalsResult.data ?? []}
        processSignalsError={signalsResult.error}
        profiles={profiles}
        profilesError={profilesResult.error}
        testResults={testResults}
      />
    </section>
  );
}

async function loadData<T>(loader: () => Promise<T>): Promise<LoadResult<T>> {
  try {
    return { data: await loader(), error: null, ok: true };
  } catch (error) {
    return { data: null, error: formatApiError(error), ok: false };
  }
}

async function loadConnectionTest(
  connectionId: string,
): Promise<ConnectionTestLoadResult> {
  try {
    return {
      connectionId,
      error: null,
      ok: true,
      result: await workbenchApi.testConnectionProfile(connectionId),
    };
  } catch (error) {
    return {
      connectionId,
      error: formatApiError(error),
      ok: false,
      result: null,
    };
  }
}
