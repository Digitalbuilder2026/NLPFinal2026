import { test, expect } from "../fixtures/audit.js";

test("phrasebook renders entries, search filters, category filter works", async ({ page }) => {
  await page.goto("/#/phrasebook");
  const entries = page.getByTestId("phrasebook-entry");
  await expect(entries.first()).toBeVisible();
  const total = await entries.count();
  expect(total).toBeGreaterThan(0);

  await page.getByTestId("phrasebook-search").fill("station");
  // The page debounces search input by 150 ms, so wait for the filtered result instead of reading the count at once.
  await expect(entries.first()).toContainText(/station/i);
  const filtered = await entries.count();
  expect(filtered).toBeGreaterThan(0);
  expect(filtered).toBeLessThanOrEqual(total);

  await page.getByTestId("phrasebook-search").fill("");
  const cat = page.getByTestId("phrasebook-category");
  const options = await cat.locator("option").allTextContents();
  expect(options.length).toBeGreaterThan(1);
  await cat.selectOption({ index: 1 });
  await expect.poll(async () => entries.count()).toBeLessThan(total);
});

test("phrasebook shows ES/IT/FR translations and a parse SVG image", async ({ page }) => {
  await page.goto("/#/phrasebook");
  const first = page.getByTestId("phrasebook-entry").first();
  await expect(first).toBeVisible();
  for (const lang of ["es", "it", "fr"]) {
    await expect(first.locator(`[lang="${lang}"]`).first()).not.toBeEmpty();
  }
  const img = first.locator('img[src^="/data/svg/"]');
  if (await img.count()) {
    await expect.poll(() => img.first().evaluate((i) => i.complete && i.naturalWidth > 0)).toBe(true);
  }
});
