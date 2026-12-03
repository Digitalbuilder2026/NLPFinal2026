// Definition of Done #2: zero requests to any host other than the site origin.
// The shared `audit` fixture (auto) already fails every test on an outside request; this spec exercises every page
// plus one translation, prints a summary and also proves the app works with third-party hosts hard-blocked.
// Docs: https://playwright.dev/docs/network , https://playwright.dev/docs/api/class-browsercontext#browser-context-event-request
import { test, expect, openPage, SLOW } from "../fixtures/audit.js";
import { summarize } from "../fixtures/audit.js";

test.setTimeout(240_000);

test("visit every page: all requests stay on the site origin", async ({ page, audit }) => {
  await page.goto("/");
  for (const id of ["translate", "phrasebook", "insights", "evaluation", "resources"]) {
    await openPage(page, id);
    await page.waitForLoadState("networkidle");
  }
  expect(audit.inside.length).toBeGreaterThan(0);
  console.log("[audit] pages only: " + summarize(audit.inside, audit.origin));
  expect(audit.outside).toEqual([]);
});

test("@slow translate once: models, ORT WASM, Pyodide and nltk_data all load from the site", async ({ page, audit }) => {
  await page.goto("/#/translate");
  await page.getByTestId("direction-select").selectOption("en-es");
  await page.getByTestId("source-text").fill("Where is the train station near La Rambla?");
  await page.getByTestId("translate-button").click();
  await expect(page.getByTestId("translation-output")).toContainText(/\S{3,}/, { timeout: SLOW });
  await expect(page.getByTestId("nlp-status")).toContainText(/ready/i, { timeout: SLOW });
  const paths = audit.inside.map((u) => new URL(u).pathname);
  console.log("[audit] after translation: " + summarize(audit.inside, audit.origin));
  expect(paths.some((p) => p.startsWith("/models/")), "model files requested from /models/").toBe(true);
  expect(paths.some((p) => p.startsWith("/pyodide/")), "Pyodide requested from /pyodide/").toBe(true);
  expect(paths.some((p) => p.startsWith("/nltk_data/")), "NLTK data requested from /nltk_data/").toBe(true);
  expect(paths.some((p) => p.startsWith("/ort/") || p.includes("ort-wasm")), "ORT WASM requested from /ort/").toBe(true);
  expect(audit.outside).toEqual([]);
});

test("@slow app still works when every third-party host is blocked", async ({ page, context, baseURL }) => {
  const origin = new URL(baseURL).origin;
  const blocked = [];
  await context.route("**/*", (route) => {
    const u = route.request().url();
    if (u.startsWith("data:") || u.startsWith("blob:") || new URL(u).origin === origin) return route.continue();
    blocked.push(u);
    return route.abort();
  });
  await page.goto("/#/translate");
  await page.getByTestId("direction-select").selectOption("en-es");
  await page.getByTestId("source-text").fill("Where is the hotel?");
  await page.getByTestId("translate-button").click();
  await expect(page.getByTestId("translation-output")).toContainText(/\S{3,}/, { timeout: SLOW });
  expect(blocked, "app tried to reach third-party hosts").toEqual([]);
});
