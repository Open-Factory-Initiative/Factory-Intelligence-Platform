import { ApiErrorPanel } from "../components/demo-state";
import {
  type Area,
  type Equipment,
  type FactoryEvent,
  type ProcessSignal,
  type ProtocolConnectionProfile,
  formatApiError,
  getApiBaseUrl,
  workbenchApi,
} from "../../lib/api-client";
import { TagSourceBrowserWorkspace } from "./tag-source-browser-workspace";

export const dynamic = "force-dynamic";

type LoadResult<T> =
  | { data: T; error: null; ok: true }
  | { data: null; error: string; ok: false };

export default async function TagSourceBrowserPage() {
  const [profilesResult, signalsResult, equipmentResult, areasResult, eventsResult] =
    await Promise.all([
      loadData(() => workbenchApi.listConnectionProfiles()),
      loadData(() => workbenchApi.listProcessSignals()),
      loadData(() => workbenchApi.listEquipment()),
      loadData(() => workbenchApi.listAreas()),
      loadData(() => workbenchApi.listEvents()),
    ]);

  const pageError =
    profilesResult.error ??
    signalsResult.error ??
    equipmentResult.error ??
    areasResult.error ??
    eventsResult.error ??
    null;

  return (
    <section className="protocol-operations-page tag-source-browser-page">
      {pageError !== null ? <ApiErrorPanel message={pageError} /> : null}
      <TagSourceBrowserWorkspace
        apiBaseUrl={getApiBaseUrl()}
        areas={areasResult.data ?? ([] satisfies Area[])}
        areasError={areasResult.error}
        equipment={equipmentResult.data ?? ([] satisfies Equipment[])}
        equipmentError={equipmentResult.error}
        events={eventsResult.data ?? ([] satisfies FactoryEvent[])}
        eventsError={eventsResult.error}
        processSignals={signalsResult.data ?? ([] satisfies ProcessSignal[])}
        processSignalsError={signalsResult.error}
        profiles={profilesResult.data ?? ([] satisfies ProtocolConnectionProfile[])}
        profilesError={profilesResult.error}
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
