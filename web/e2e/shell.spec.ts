import { expect, test } from "@playwright/test";

const pages = ["/", "/portfolio", "/analysis", "/methodology", "/coverage", "/privacy", "/disclaimer"];

for (const path of pages) {
  test(`${path} renders the shell and the disclaimer`, async ({ page }) => {
    await page.goto(path);
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.getByTestId("disclaimer")).toContainText("not investment advice");
    await expect(page.getByTestId("disclaimer")).toContainText("SEBI-registered");
  });
}

test("theme toggle switches to dark and survives a reload", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const html = page.locator("html");
  await expect(html).not.toHaveClass(/dark/);
  await page.getByTestId("theme-toggle").click();
  await expect(html).toHaveClass(/dark/);
  await page.reload();
  await expect(html).toHaveClass(/dark/);
});

test("dynamic pages reject bad params with a 404", async ({ page }) => {
  for (const path of ["/stocks/not-an-isin", "/compare/same-vs-same", "/funds/Bad_Slug"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
  }
});

test("dynamic pages accept valid params", async ({ page }) => {
  await page.goto("/stocks/INE000A01010");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("INE000A01010");
  await page.goto("/compare/sample-fund-a-vs-sample-fund-b");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("sample-fund-a");
});

test("no horizontal scroll at 360px", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/");
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("skip link moves focus to main content", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to content" });
  await expect(skip).toBeFocused();
});
