import { test, expect, openPage } from "../fixtures/audit.js";

const PAGES = ["translate", "phrasebook", "insights", "evaluation", "resources"];

test("all five pages render via header links", async ({ page }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  for (const id of PAGES) {
    await openPage(page, id);
    await expect(page.locator("main")).toBeVisible();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  }
  expect(errors, "uncaught page errors").toEqual([]);
});

test("Resources is linked from header and footer", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("nav-resources")).toBeVisible();
  await expect(page.getByTestId("footer-resources")).toBeVisible();
  await page.getByTestId("footer-resources").click();
  await expect(page).toHaveURL(/#\/resources/);
  await expect(page.getByTestId("resources-list")).toBeVisible();
});

test("footer GitHub link points at the repository", async ({ page }) => {
  await page.goto("/");
  const href = await page.getByTestId("footer-github").getAttribute("href");
  expect(href).toMatch(/^https:\/\/github\.com\/Digitalbuilder2026\/NLPFinal2026\/?$/);
});

test("keyboard-only: header links reachable with Tab and activated with Enter", async ({ page }) => {
  await page.goto("/");
  let reached = false;
  for (let i = 0; i < 15 && !reached; i++) {
    await page.keyboard.press("Tab");
    reached = await page.evaluate(() => document.activeElement?.getAttribute("data-testid") === "nav-phrasebook");
  }
  expect(reached, "nav-phrasebook never received focus via Tab").toBe(true);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#\/phrasebook/);
});
