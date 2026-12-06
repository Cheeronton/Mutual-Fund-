import { expect, type Page, test } from "@playwright/test";

async function addFund(page: Page, query: string, name: string) {
  const box = page.getByRole("combobox", { name: "Search for a fund" });
  await box.fill(query);
  await expect(page.getByRole("option", { name: new RegExp(name) })).toBeVisible();
  await box.press("Enter");
  await expect(box).toHaveValue("");
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.clear());
  await page.reload();
});

test("search, add funds, enter amounts, see the matrix and open a pair", async ({ page }) => {
  await addFund(page, "sample flexi", "Sample Flexi Cap Fund");
  await addFund(page, "sample large", "Sample Large Cap Fund");
  await addFund(page, "demo mid", "Demo Mid Cap Fund");
  await page.getByRole("link", { name: "Check overlap" }).click();
  await page.getByRole("textbox", { name: "Amount in ₹ for Sample Flexi Cap Fund" }).fill("1,00,000");
  await page.getByRole("textbox", { name: "Amount in ₹ for Sample Large Cap Fund" }).fill("50,000");
  await page.getByRole("textbox", { name: "Amount in ₹ for Demo Mid Cap Fund" }).fill("50,000");
  await page.getByRole("link", { name: "Check overlap" }).click();
  await expect(page).toHaveURL(/\/analysis$/);

  const main = page.locator("#main");
  await expect(main.getByText("These figures come from invented SAMPLE portfolios")).toBeVisible();
  await expect(
    main.getByText("Based on ₹2,00,000 across the funds with published portfolios."),
  ).toBeVisible();
  await expect(main.getByText("Disclosure dates differ")).toBeVisible();
  await expect(main.getByText("Portfolio as of 30 Nov 2026").first()).toBeVisible();
  await expect(main.getByText("Highest pairwise overlap")).toBeVisible();

  const cells = main.getByRole("button", { name: /^Fund [A-C] and Fund [A-C]: [\d.]+% overlap/ });
  await expect(cells).toHaveCount(6);

  await main.getByRole("button", { name: /^Fund B and Fund C:/ }).click();
  const pair = main.getByRole("region", { name: /Pair detail/ });
  await expect(pair.getByRole("heading", { name: /Fund B and Fund C/ })).toBeVisible();
  await expect(pair.getByText(/of Fund B is in stocks Fund C also owns/)).toBeVisible();
  await expect(pair.getByRole("table")).toBeVisible();

  const holdings = main.getByRole("region", { name: "What you own across all funds" });
  await expect(holdings.getByRole("columnheader", { name: "Your ₹" })).toBeVisible();
  await holdings.getByRole("searchbox", { name: "Filter by stock or sector" }).fill("Company 001");
  await expect(holdings.getByRole("rowheader", { name: /Company 001/ })).toBeVisible();
});

test("options re-run the analysis", async ({ page }) => {
  await addFund(page, "demo balanced", "Demo Balanced Advantage Fund");
  await addFund(page, "demo sample 50", "Demo Sample 50 Index Fund");
  await page.goto("/analysis");
  const main = page.locator("#main");
  const cell = main.getByRole("button", { name: /^Fund A and Fund B:/ });
  const before = await cell.getAttribute("aria-label");
  await expect(
    main.getByText("No amounts entered, so every fund is counted as an equal amount."),
  ).toBeVisible();
  await main.getByRole("radio", { name: "Look through" }).click();
  await expect(cell).not.toHaveAttribute("aria-label", before ?? "");
});

test("asks for two funds first", async ({ page }) => {
  await page.goto("/analysis");
  await expect(page.locator("#main").getByText("Add at least two funds on the")).toBeVisible();
});
