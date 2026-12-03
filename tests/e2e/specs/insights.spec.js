import { test, expect } from "../fixtures/audit.js";

test("insights renders top words, key phrases, brands/landmarks and aspects", async ({ page }) => {
  await page.goto("/#/insights");
  for (const id of ["insights-top-words", "insights-key-phrases", "insights-aspects"]) {
    await expect(page.getByTestId(id)).toBeVisible();
    expect((await page.getByTestId(id).innerText()).trim().length).toBeGreaterThan(10);
  }
  const hasBrandsOrLandmarks =
    (await page.getByTestId("insights-brands").count()) + (await page.getByTestId("insights-landmarks").count());
  expect(hasBrandsOrLandmarks).toBeGreaterThan(0);
});

test("city switch changes content", async ({ page }) => {
  await page.goto("/#/insights");
  const sel = page.getByTestId("insights-city-select");
  await expect(sel).toBeVisible();
  const words = page.getByTestId("insights-top-words");
  await expect(words).toBeVisible();
  const cities = await sel.locator("option").evaluateAll((o) => o.map((x) => x.value));
  expect(cities.length).toBeGreaterThanOrEqual(3);
  const seen = new Set();
  for (const c of cities) {
    await sel.selectOption(c);
    await expect(words).toBeVisible();
    seen.add(await words.innerText());
  }
  expect(seen.size, "top words identical for all cities").toBeGreaterThan(1);
});
