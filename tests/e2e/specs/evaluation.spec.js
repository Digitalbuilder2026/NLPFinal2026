import { test, expect } from "../fixtures/audit.js";

test("evaluation page shows BLEU chart with 6 bars, confusion matrix and ablation", async ({ page }) => {
  await page.goto("/#/evaluation");
  const bleu = page.getByTestId("eval-bleu-chart");
  await expect(bleu).toBeVisible();
  // bars are SVG <rect> (or elements marked data-bar); require 6
  const bars = bleu.locator("[data-bar], rect.bar, svg rect.bar");
  await expect(bars).toHaveCount(6);
  await expect(page.getByTestId("eval-confusion")).toBeVisible();
  await expect(page.getByTestId("eval-ablation")).toBeVisible();
});

test("rendered BLEU numbers match eval.json", async ({ page, request, baseURL }) => {
  const res = await request.get(new URL("/data/eval.json", baseURL).href);
  expect(res.ok()).toBe(true);
  const ev = await res.json();
  await page.goto("/#/evaluation");
  const text = await page.getByTestId("eval-bleu-chart").innerText();
  for (const [dir, row] of Object.entries(ev.bleu.directions)) {
    expect(text, `BLEU for ${dir}`).toContain(row.bleu.toFixed(1));
  }
});

test("evaluation page explains method and credits", async ({ page }) => {
  await page.goto("/#/evaluation");
  await expect(page.getByRole("heading", { name: /how it works|evaluation/i }).first()).toBeVisible();
  await expect(page.locator("main")).toContainText(/NLTK/);
  await expect(page.locator("main")).toContainText(/spaCy/);
});
