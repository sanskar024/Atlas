import { test, expect } from "@playwright/test";
test("acknowledge, review and verify", async ({ page }) => {
  await page.goto("/");
  async function login(role: string) {
    await page.getByLabel("Token").fill(process.env[role]!);
    await page.getByText("Connect", { exact: true }).click();
    await expect(page.getByText("Cloud inventory")).toBeVisible();
  }
  const click = async (name: string) => {
    await page.getByRole("button", { name, exact: true }).click();
  };
  await login("OPERATOR");
  await click("Acknowledge");
  await expect(page.getByText("Acknowledged")).toBeVisible();
  await click("Propose fix");
  await expect(page.getByText("proposed", { exact: true })).toBeVisible();
  await page.getByTitle("Switch account").click();
  await login("REVIEWER");
  await click("Review");
  await click("Approve");
  await expect(page.getByText("approved", { exact: true })).toBeVisible();
  await page.getByTitle("Switch account").click();
  await login("OPERATOR");
  await click("Apply");
  await click("Verify");
  await expect(page.getByText("verified", { exact: true })).toBeVisible();
  await page.screenshot({ path: ".local/console.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await click("Rollback");
  await expect(page.getByText("rolled_back", { exact: true })).toBeVisible();
});
