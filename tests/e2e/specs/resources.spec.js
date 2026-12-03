import { test, expect, openPage } from "../fixtures/audit.js";

const MUST_CONTAIN = [
  ["repo", /github\.com\/Digitalbuilder2026\/NLPFinal2026\/?$/],
  ["readme guide", /github\.com\/Digitalbuilder2026\/NLPFinal2026.*#readme/],
  ["nltk", /nltk\.org/],
  ["spacy", /spacy\.io/],
  ["pyodide", /pyodide\.org/],
  ["transformers.js", /huggingface\.co\/docs\/transformers\.js|github\.com\/huggingface\/transformers\.js/],
  ["onnxruntime", /onnxruntime\.ai/],
  ["netlify docs", /docs\.netlify\.com/],
  ["playwright", /playwright\.dev/],
  ["pytest", /docs\.pytest\.org/],
];

test("Resources page lists >= 30 https links incl. required ones", async ({ page }) => {
  await page.goto("/#/resources");
  const links = page.getByTestId("resource-link");
  await expect(links.first()).toBeVisible();
  const hrefs = await links.evaluateAll((els) => els.map((e) => e.getAttribute("href")));
  expect(hrefs.length).toBeGreaterThanOrEqual(30);
  for (const h of hrefs) expect(h, "all resource links must be https").toMatch(/^https:\/\//);
  for (const [name, re] of MUST_CONTAIN) {
    expect(hrefs.some((h) => re.test(h)), `missing resource link: ${name}`).toBe(true);
  }
  // spaCy model cards: en/es/it/fr
  const spacyModels = hrefs.filter((h) => /spacy\.io\/models/.test(h));
  expect(spacyModels.length, "4 spaCy model cards (en/es/it/fr)").toBeGreaterThanOrEqual(4);
  // both datasets (515k hotel reviews + Tatoeba)
  expect(hrefs.some((h) => /515k-Hotel-Reviews/i.test(h)), "515k hotel reviews dataset link").toBe(true);
  expect(hrefs.some((h) => /tatoeba/i.test(h)), "Tatoeba dataset link").toBe(true);
});

test("external links open safely (rel noopener)", async ({ page }) => {
  await page.goto("/#/resources");
  const links = page.getByTestId("resource-link");
  await expect(links.first()).toBeVisible();
  const bad = await links.evaluateAll((els) =>
    els.filter((e) => e.target === "_blank" && !/noopener/.test(e.rel)).map((e) => e.href));
  expect(bad).toEqual([]);
});

test("Resources reachable from header nav", async ({ page }) => {
  await page.goto("/");
  await openPage(page, "resources");
  await expect(page.getByTestId("resources-list")).toBeVisible();
});
