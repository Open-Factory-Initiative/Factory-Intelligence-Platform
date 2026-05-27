import { expect, type Page, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import path from "node:path";

const repoRoot = path.resolve(__dirname, "../../..");
const detectionId = "det_fill_weight_gradual_drift";
const recommendationPath = `/recommendations?detection_id=${detectionId}`;

test("walks the external-source Operations Workbench demo path", async ({ page }) => {
  resetDemoState();

  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to main content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Overview" })).toBeVisible();
  await expect(page.getByText("Connections", { exact: true })).toBeVisible();
  await expect(page.getByText("Protocol Diagnostics", { exact: true })).toBeVisible();
  await expect(page.getByText("Tag/Source Browser", { exact: true })).toBeVisible();
  await expect(page.getByRole("region", { name: "Workbench status strip" })).toHaveCount(0);
  await expect(page.getByText("Data freshness")).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Configure Connections" }).first()).toBeVisible();
  const contextQuestion = page.getByRole("textbox", {
    name: "Ask about current factory context",
  });
  await expect(contextQuestion).toBeVisible();
  await page
    .getByRole("textbox", { name: "Ask about current factory context" })
    .fill("What is the most important finding right now?");
  await page.getByRole("button", { name: "Ask" }).click();
  await expect(page.getByText("supported", { exact: true })).toBeVisible();
  await expect(page.getByText("highest-priority finding")).toBeVisible();
  await page.locator(`a[href="/detections/${detectionId}"]`).first().click();
  await expect(page.getByRole("heading", { name: "Detection detail" })).toBeVisible();
  await page.locator('a[href="/"]').first().click();
  await page.locator('a[href="/connections"]').first().click();
  const duplicateSourceProfiles = await createDuplicateSourceConnectionProfiles(page);
  await page.locator('a[href="/protocol-diagnostics"]').first().click();
  await expect(page.getByRole("heading", { name: "Protocol Diagnostics" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Protocol and platform health" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Connection Diagnostics" })).toBeVisible();
  await expect(page.getByRole("table").first()).toContainText("Last test result");
  await expect(page.getByRole("table").first()).toContainText(
    duplicateSourceProfiles.displayNames[0],
  );
  await expect(page.getByRole("table").first()).toContainText("disabled");
  await expect(page.getByRole("table").first()).toContainText(
    "Connection profile is disabled; no protocol test was attempted.",
  );
  await expect(page.getByRole("heading", { name: "Source Mapping Table" })).toBeVisible();
  await expect(page.getByLabel("Search mappings")).toBeVisible();
  await expect(page.getByText("Local Demo-Factory validation next steps")).toBeVisible();
  await expect(page.getByText("docker compose ps")).toBeVisible();
  await page.getByLabel("Search mappings").fill("playwright");
  await expect(page.getByRole("table").nth(1)).toContainText("playwright");
  await page.locator('a[href="/tag-source-browser"]').first().click();
  await expect(page.getByRole("heading", { name: "Tag/Source Browser" })).toBeVisible();
  await expect(page.getByLabel("Filter by protocol")).toBeVisible();
  await expect(page.getByLabel("Filter by mapping status")).toBeVisible();
  await expect(page.getByLabel("Filter by mapped area")).toBeVisible();
  await expect(page.getByLabel("Filter by mapped asset")).toBeVisible();
  await expect(page.getByLabel("Filter by quality or status")).toBeVisible();
  await expect(page.getByLabel("Search source entries")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Source Entries" })).toBeVisible();
  await expect(page.getByText("Grouped by:")).toBeVisible();
  await expect(page.getByRole("button", { name: "Source" })).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Search source entries").fill(duplicateSourceProfiles.searchToken);
  const sourceSummary = page.getByLabel("Filtered source summary");
  await expect(sourceSummary.getByText("2 entries")).toBeVisible();
  await expect(sourceSummary.getByText("1 unique source")).toBeVisible();
  await expect(sourceSummary.getByText("2 disabled")).toBeVisible();
  await expect(page.getByText("ns=2;s=Line1.FillWeight").first()).toBeVisible();
  await page.getByText("ns=2;s=Line1.FillWeight").first().click();
  await expect(page.getByRole("table").first()).toContainText(duplicateSourceProfiles.displayNames[0]);
  await expect(page.getByRole("table").first()).toContainText(duplicateSourceProfiles.displayNames[1]);
  await page.getByRole("row", { name: new RegExp(duplicateSourceProfiles.displayNames[0]) }).click();
  await expect(page.getByRole("dialog", { name: "Source Details" })).toBeVisible();
  await expect(page.getByRole("dialog", { name: "Source Details" })).toContainText("Copy source/tag");
  await page.getByRole("button", { name: "Close source details" }).click();
  await page.getByRole("button", { name: "Connection" }).click();
  await expect(page.getByRole("button", { name: "Connection" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Asset" }).click();
  await expect(page.getByRole("button", { name: "Asset" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "FactoryEvent" }).click();
  await expect(page.getByRole("button", { name: "FactoryEvent" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Flat list" }).click();
  await expect(page.getByRole("button", { name: "Flat list" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("table").first()).toContainText("Line1.FillWeight");
  await page.getByLabel("Filter by mapping status").selectOption("mapped");
  await expect(page.getByText("No sources match the current filters.")).toBeVisible();
  await page
    .getByLabel("Active filters")
    .getByRole("button", { name: "Reset filters" })
    .click();
  await page.locator('a[href="/"]').first().click();
  await expect(page.getByText("Synthetic local scenario; not real plant data.")).toHaveCount(0);
  await expect(page.getByText("API target").first()).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Greenville Manufacturing Site" })).toBeVisible();
  await expect(page.getByText("Active Cases")).toBeVisible();
  await expect(page.getByText("Pending Reviews")).toBeVisible();
  await expect(page.getByText("Factory Context", { exact: true })).toBeVisible();
  await expect(page.getByRole("img", { name: "Factory context graph" })).toBeVisible();
  await expect(page.getByText("Operational Context")).toBeVisible();
  await expect(page.getByText("Priority Case", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Review case" })).toBeVisible();
  await expect(page.getByText("Integration & Governance")).toBeVisible();
  await expect(page.getByText("Severity", { exact: true })).toBeVisible();
  await expect(page.getByText("medium", { exact: true })).toBeVisible();

  await page.locator('a[href="/detections"]').first().click();
  await expect(page.getByRole("heading", { name: "Detections" })).toBeVisible();
  await expect(
    page.getByText("Process Sentinel cases generated from monitored process signals"),
  ).toBeVisible();

  await page.locator(`a[href="/detections/${detectionId}"]`).click();
  await expect(page.getByRole("heading", { name: "Detection detail" })).toBeVisible();
  await expect(page.getByText("Status", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Why this was flagged" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Evidence timeline" })).toBeVisible();
  await expect(page.getByText("Recent fill weight average is higher than baseline")).toBeVisible();
  await expect(page.getByText("Recent quality checks are near the upper spec limit")).toBeVisible();
  await expect(page.getByText("Related batches").first()).toBeVisible();
  await expect(page.getByText("BATCH-DEMO-1007").first()).toBeVisible();
  await expect(page.getByText("Related work orders").first()).toBeVisible();
  await expect(page.getByText("WO-DEMO-1007").first()).toBeVisible();
  await expect(page.getByText("checkweigher_cw_201")).toBeVisible();

  await page.getByRole("link", { name: "Recommendation review" }).click();
  await expect(page.getByRole("heading", { name: "Recommendation review" })).toBeVisible();
  await expect(page.getByText("Recommendations are advisory decision support")).toBeVisible();
  await expect(page.getByText("Risk level", { exact: true })).toBeVisible();
  await recordDecision(page, "Approve", "approved");

  resetDemoState();
  await page.goto(recommendationPath);
  await expect(page.getByRole("heading", { name: "Recommendation review" })).toBeVisible();
  await recordDecision(page, "Reject", "rejected");

  resetDemoState();
  await page.goto(recommendationPath);
  await expect(page.getByRole("heading", { name: "Recommendation review" })).toBeVisible();
  await recordDecision(page, "Defer", "deferred");

  await page.locator(`a[href="/rca-capa-draft?detection_id=${detectionId}"]`).click();
  await expect(page.getByRole("heading", { name: "RCA/CAPA Draft" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Problem statement" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Evidence summary" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Recommended containment" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "CAPA placeholder" })).toBeVisible();
  await expect(page.getByText("Human review", { exact: true })).toBeVisible();
  await expect(page.getByText("Required", { exact: true })).toBeVisible();

  await page.goto("/detections/not-a-current-demo-detection");
  await expect(page.getByRole("heading", { name: "Detection detail" })).toBeVisible();
  await expect(page.getByRole("status")).toContainText("Detection not found");
  await expect(page.getByRole("status")).toContainText("Next step:");
  await expect(page.getByRole("status")).toContainText("service health");
});

async function createDuplicateSourceConnectionProfiles(page: Page) {
  const createdDisplayNames: string[] = [];
  const searchToken = `playwright-${Date.now()}`;

  await expect(page.getByRole("heading", { name: "Connections" })).toBeVisible();
  await expect(page.getByRole("table")).toContainText("Connection display name");
  await expect(page.getByRole("table")).toContainText("Connection status");

  for (const index of [1, 2]) {
    const profileId = `${searchToken}-${index}`;
    const displayName = `Playwright disabled OPC-UA profile ${profileId}`;
    createdDisplayNames.push(displayName);

    await page.getByRole("button", { name: "Add connection profile" }).click();
    const modal = page.getByRole("dialog", { name: "Profile definition" });
    await expect(modal).toBeVisible();
    await expect(modal.getByText("OPC-UA controls")).toBeVisible();
    await expect(modal.getByText("MQTT", { exact: true })).toBeVisible();
    await expect(modal.getByText("BACnet", { exact: true })).toBeVisible();
    await expect(modal.getByText("does not start ingestion")).toBeVisible();
    await expect(modal.getByText("does not write to PLC")).toBeVisible();
    await expect(modal.getByLabel("Enabled for read-only diagnostics")).not.toBeChecked();

    await modal.getByLabel("Profile ID").fill(profileId);
    await modal.getByLabel("Display name").fill(displayName);
    await modal.getByLabel("Endpoint").fill("opc.tcp://127.0.0.1:4840/ofi-playwright");
    await modal.getByLabel("Mapping reference").fill(`mapping://${searchToken}/opcua`);
    await modal.getByLabel("Node IDs").fill("ns=2;s=Line1.FillWeight");
    await modal.getByRole("button", { name: "Create profile" }).click();

    await expect(modal.getByRole("status")).toContainText(`Created OPC-UA profile ${profileId}.`);
    await modal.getByRole("button", { name: "Close profile definition" }).click();
    const profileRow = page.locator("tr").filter({
      hasText: displayName,
    });
    await expect(profileRow).toContainText("disabled");

    if (index === 1) {
      await profileRow
        .getByRole("link", { name: displayName })
        .click();
      const prefilledModal = page.getByRole("dialog", {
        name: `Profile definition: ${displayName}`,
      });
      await expect(prefilledModal.getByLabel("Profile ID")).toHaveValue(profileId);
      await expect(prefilledModal.getByLabel("Display name")).toHaveValue(displayName);
      await prefilledModal.getByRole("button", { name: "Close profile definition" }).click();
      await profileRow.getByRole("button", { name: "Test" }).click();
      await expect(profileRow).toContainText("disabled");
    }
  }

  return { displayNames: createdDisplayNames, searchToken };
}

async function recordDecision(
  page: Page,
  action: "Approve" | "Reject" | "Defer",
  expectedDecision: "approved" | "rejected" | "deferred",
) {
  await expect(page.getByRole("button", { name: action })).toBeDisabled();
  await page.getByLabel("Reviewer Name").fill(`quality_engineer_${expectedDecision}`);
  await page
    .getByLabel("Decision reason")
    .fill(`Playwright smoke test recorded a ${expectedDecision} disposition.`);
  await expect(page.getByRole("button", { name: action })).toBeEnabled();
  await expect(page.locator("#decision-submit-status")).toContainText(
    "Decision actions are available.",
  );
  await page.getByRole("button", { name: action }).focus();
  await page.keyboard.press("Enter");

  const feedback = page.locator(".decision-result");
  await expect(feedback).toContainText(`Disposition recorded: ${expectedDecision}`);
  await expect(feedback).toContainText(`Reviewer: quality_engineer_${expectedDecision}`);
  await expect(feedback).toContainText(`Updated status: ${expectedDecision}`);
  await expect(feedback).toContainText("not a validated production audit record");
}

function resetDemoState() {
  try {
    execFileSync("make", ["demo"], {
      cwd: repoRoot,
      encoding: "utf8",
      stdio: "pipe",
    });
  } catch (error) {
    const details =
      error instanceof Error && "stdout" in error && "stderr" in error
        ? `\nstdout:\n${String(error.stdout)}\nstderr:\n${String(error.stderr)}`
        : "";
    throw new Error(`Failed to prepare deterministic legacy demo state.${details}`);
  }
}
