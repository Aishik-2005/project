import { test, expect } from "@playwright/test";

test.describe("CivicPredict E2E Flow", () => {
  test("login page loads and displays municipal console branding", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByText("CivicPredict Command")).toBeVisible();
    await expect(page.getByLabel("Municipal Officer Email")).toBeVisible();
  });
});
