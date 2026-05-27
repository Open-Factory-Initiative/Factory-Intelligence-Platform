const fallbackApiBaseUrl = "http://127.0.0.1:8000";

function cleanBaseUrl(value: string | undefined): string | undefined {
  return value?.replace(/\/$/, "");
}

export const apiBaseUrl =
  cleanBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL) ?? fallbackApiBaseUrl;

export function getRequestApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    return apiBaseUrl;
  }

  return cleanBaseUrl(process.env.FIP_API_URL) ?? apiBaseUrl;
}
