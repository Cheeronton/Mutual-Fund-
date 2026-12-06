import { expect, type Page, test } from "@playwright/test";

async function addFund(page: Page, query: string, name: string, label = "Search for a fund") {
  const box = page.getByRole("combobox", { name: label });
  await box.fill(query);
  const option = page.getByRole("option", { name: new RegExp(name) });
  await expect(option).toBeVisible();
  await box.press("Enter");
  await expect(box).toHaveValue("");
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.clear());
  await page.reload();
});

test("search, add three funds, enter amounts, share a link", async ({ page, browser }) => {
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await addFund(page, "sample large", "Sample Large Cap Fund");
  await addFund(page, "demo mid", "Demo Mid Cap Fund");
  const chips = page.getByRole("list", { name: "Chosen funds" }).getByRole("listitem");
  await expect(chips).toHaveCount(3);
  await expect(page.getByText("3 of 10 funds chosen.")).toBeVisible();

  // Duplicates are refused with a message.
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await expect(page.getByText("Sample Flexi Cap Fund is already in your list.")).toBeVisible();
  await expect(chips).toHaveCount(3);

  await page.getByRole("link", { name: "Check overlap" }).click();
  await expect(page).toHaveURL(/\/portfolio$/);
  await expect(page.getByTestId("holding-row")).toHaveCount(3);

  await page.getByRole("textbox", { name: "Amount in ₹ for Sample Flexi Cap Fund" }).fill("1,00,000");
  await page.getByRole("textbox", { name: "Amount in ₹ for Sample Large Cap Fund" }).fill("50000");
  await page.getByRole("radio", { name: "Enter Demo Mid Cap Fund as units" }).click();
  await page.getByRole("textbox", { name: "Units of Demo Mid Cap Fund" }).fill("643.5");
  // 643.5 units × SAMPLE NAV ₹77.70 = ₹50,000 (rounded)
  await expect(page.getByText(/NAV ₹77\.7000 as of 4 Dec 2026 · SAMPLE fixtures/)).toBeVisible();
  await expect(page.getByText("₹2,00,000")).toBeVisible();
  await expect(page.getByText("50.0% of portfolio")).toBeVisible();

  // Saved in this browser.
  await page.reload();
  await expect(page.getByRole("textbox", { name: "Amount in ₹ for Sample Flexi Cap Fund" })).toHaveValue(
    "1,00,000",
  );

  // Share link: codes and percentages only.
  await page.getByRole("button", { name: "Copy share link" }).click();
  const link = await page.evaluate(() => navigator.clipboard.readText());
  expect(link).toMatch(/\/portfolio\?p=900001:50,900011:25,900101:25$/);
  expect(link).not.toContain("100000");

  // Open it in a fresh browser: nothing is replaced until the user says so.
  const other = await browser.newContext();
  const p2 = await other.newPage();
  await p2.goto(link.replace(/^https?:\/\/[^/]+/, ""));
  await p2.getByRole("button", { name: "Open it" }).click();
  await expect(p2.getByTestId("holding-row")).toHaveCount(3);
  await expect(p2.getByRole("textbox", { name: "Allocation % for Sample Flexi Cap Fund" })).toHaveValue("50");
  await expect(p2.getByText("Total")).toBeVisible();
  await other.close();
});

test("invalid amounts are explained and block the next step", async ({ page }) => {
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await addFund(page, "sample small", "Sample Small Cap Fund");
  await page.goto("/portfolio");
  const amount = page.getByRole("textbox", { name: "Amount in ₹ for Sample Flexi Cap Fund" });
  await amount.fill("12abc");
  await expect(page.getByText("Enter an amount above ₹0.")).toBeVisible();
  await expect(amount).toHaveAttribute("aria-invalid", "true");
  await expect(page.getByRole("button", { name: "Check overlap" })).toBeDisabled();
  await amount.fill("25000");
  await expect(page.getByRole("link", { name: "Check overlap" })).toBeVisible();
});

test("with no amounts, equal amounts are assumed and said so", async ({ page }) => {
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await addFund(page, "sample small", "Sample Small Cap Fund");
  await page.goto("/portfolio");
  await expect(
    page.getByText("No amounts yet. The analysis will assume equal ₹ in each fund."),
  ).toBeVisible();
});

test("removing and clearing funds", async ({ page }) => {
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await addFund(page, "sample small", "Sample Small Cap Fund");
  await page.getByRole("button", { name: "Remove Sample Small Cap Fund" }).click();
  await expect(page.getByRole("list", { name: "Chosen funds" }).getByRole("listitem")).toHaveCount(1);
  await page.goto("/portfolio");
  await page.getByRole("button", { name: "Clear all" }).click();
  await page.getByRole("button", { name: "Yes, remove all funds" }).click();
  await expect(page.locator("#main").getByText("No funds added yet.")).toBeVisible();
});

test("search finds nothing politely and hides debt funds", async ({ page }) => {
  const box = page.getByRole("combobox", { name: "Search for a fund" });
  await box.fill("liquid");
  await expect(page.getByText(/No equity or hybrid funds match/)).toBeVisible();
});

test("top-bar search opens the fund page", async ({ page }) => {
  const box = page.getByRole("combobox", { name: "Search funds" });
  test.skip(!(await box.isVisible()), "top-bar search is hidden at this width");
  await box.fill("demo mid");
  await expect(page.getByRole("option", { name: /Demo Mid Cap Fund/ })).toBeVisible();
  await box.press("Enter");
  await expect(page).toHaveURL(/\/funds\/demo-mid-cap-fund$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Demo Mid Cap Fund");
  await page.getByRole("button", { name: "Add to portfolio" }).click();
  await expect(page.getByText("In your portfolio.")).toBeVisible();
});
