// @slow: loads Pyodide + NLTK and ONNX models from the site itself. Run: npx playwright test --grep @slow
import { test, expect, SLOW } from "../fixtures/audit.js";

test.setTimeout(240_000);

async function waitNlpReady(page) {
  await expect(page.getByTestId("nlp-status")).toContainText(/ready/i, { timeout: SLOW });
}

async function translate(page, direction, text) {
  await page.getByTestId("direction-select").selectOption(direction);
  await page.getByTestId("source-text").fill(text);
  await page.getByTestId("translate-button").click();
}

test("@slow NLTK worker analyzes a negative review and shows the tone warning", async ({ page }) => {
  await page.goto("/#/translate");
  await waitNlpReady(page);
  await page.getByTestId("direction-select").selectOption("en-es");
  await page.getByTestId("source-text").fill("The room was dirty and the staff were rude.");
  await page.getByTestId("translate-button").click();
  await expect(page.getByTestId("analysis-panel")).toBeVisible({ timeout: SLOW });
  await expect(page.getByTestId("tone-warning")).toBeVisible({ timeout: SLOW });
  const compound = parseFloat((await page.getByTestId("vader-score").innerText()).match(/-?\d+(\.\d+)?/)[0]);
  expect(compound).toBeLessThan(-0.05);
});

test("@slow EN to ES keeps La Rambla highlighted and outputs Spanish", async ({ page }) => {
  await page.goto("/#/translate");
  await translate(page, "en-es", "Where is the train station near La Rambla?");
  const out = page.getByTestId("translation-output");
  await expect(out).toContainText(/\S{3,}/, { timeout: SLOW });
  await expect(out).toContainText("La Rambla");
  await expect(out).toContainText(/estaci[oó]n|d[oó]nde/i);
  const hl = page.getByTestId("entity-highlight");
  await expect(hl.filter({ hasText: "La Rambla" }).first()).toBeVisible();
});

test("@slow FR to EN direction works", async ({ page }) => {
  await page.goto("/#/translate");
  await translate(page, "fr-en", "Où est la gare ?");
  const out = page.getByTestId("translation-output");
  await expect(out).toContainText(/station|train|where/i, { timeout: SLOW });
});

for (const [dir, text, re] of [
  ["es-en", "¿Dónde está el hotel?", /hotel|where/i],
  ["en-it", "Where is the hotel?", /dov|hotel|albergo/i],
  ["it-en", "Dov'è la stazione?", /station|where/i],
  ["en-fr", "Where is the hotel?", /où|hôtel|hotel/i],
]) {
  test(`@slow direction ${dir} translates`, async ({ page }) => {
    await page.goto("/#/translate");
    await translate(page, dir, text);
    await expect(page.getByTestId("translation-output")).toContainText(re, { timeout: SLOW });
  });
}
