import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
test("analyst follows replay and records monitoring", async ({ page }) => {
  const reason =
    "Replay only. No independent accounting. " + crypto.randomUUID();
  await page.goto("/");
  await page.getByLabel("Username").fill("operator");
  await page
    .getByLabel("Password")
    .fill(readFileSync("../runtime/operator", "utf8"));
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Source").selectOption("jump01");
  await page.getByText("related-success").click();
  await expect(page.locator(".fact")).toHaveCount(6);
  await page.getByLabel("Disposition").selectOption("monitoring");
  await page.getByLabel("Reason").fill(reason);
  await page.getByText("Record decision").click();
  await expect(page.getByText("Decision recorded")).toBeVisible();
  await page.reload();
  await expect(page.getByText(reason)).toBeVisible();
  await page.getByText("All incidents").click();
  await expect(page.getByLabel("Source")).toHaveValue("jump01");
  await page.getByText("Sign out").click();
  await expect(page.getByLabel("Password")).toBeVisible();
});
