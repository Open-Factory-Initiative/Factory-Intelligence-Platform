import { defineConfig } from "@playwright/test";
import path from "node:path";

const webRoot = __dirname;
const repoRoot = path.resolve(__dirname, "../..");
const apiPort = process.env.PLAYWRIGHT_API_PORT ?? "8000";
const webPort = process.env.PLAYWRIGHT_WEB_PORT ?? "3000";
const apiUrl = `http://127.0.0.1:${apiPort}`;
const webUrl = process.env.PLAYWRIGHT_BASE_URL ?? `http://127.0.0.1:${webPort}`;

export default defineConfig({
  expect: {
    timeout: 10_000,
  },
  fullyParallel: false,
  reporter: [["list"]],
  testDir: "./e2e",
  timeout: 90_000,
  use: {
    baseURL: webUrl,
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command:
        `.venv/bin/uvicorn factory_api.main:app --app-dir services/api --host 127.0.0.1 --port ${apiPort}`,
      cwd: repoRoot,
      env: {
        FACTORY_API_CORS_ORIGINS: webUrl,
        FACTORY_EVENTS_STORE: ".local/storage/fill_weight_drift_demo_events.jsonl",
        PYTHONPATH:
          "packages/factory-events:services/simulator:services/ingestion:services/process-sentinel:services/api",
        SENTINEL_STATE_DIR: ".local/storage/fill_weight_drift_demo_sentinel",
      },
      reuseExistingServer: false,
      timeout: 30_000,
      url: `${apiUrl}/health`,
    },
    {
      command: `npm run dev -- --port ${webPort}`,
      cwd: webRoot,
      env: {
        NEXT_PUBLIC_API_BASE_URL: apiUrl,
      },
      reuseExistingServer: false,
      timeout: 45_000,
      url: webUrl,
    },
  ],
  workers: 1,
});
