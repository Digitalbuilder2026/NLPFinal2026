// @slow: EN->ES, EN->IT, EN->FR back to back in ONE page session (forces the translator's LRU model eviction),
// with timings (NLTK worker ready, first and warm translation per direction) for the performance budget in doc 07.
// Docs: https://playwright.dev/docs/api/class-page#page-event-console , https://playwright.dev/docs/network
import { test, expect, SLOW } from "../fixtures/audit.js";

test.setTimeout(360_000);

test("@slow EN to ES, IT, FR back to back: no errors, sensible output, timings", async ({ page, audit }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push("console.error: " + m.text()); });

  const failed = [];
  page.on("requestfailed", (r) => failed.push(`${r.url()} ${r.failure()?.errorText}`));
  const t0 = Date.now();
  await page.goto("/#/translate");
  await expect(page.getByTestId("nlp-status")).toContainText(/ready/i, { timeout: SLOW });
  const nltkReadyS = (Date.now() - t0) / 1000;

  const cases = [
    ["en-es", "Where is the train station near La Rambla?", /estaci[oó]n/i, "La Rambla"],
    ["en-it", "Where is the train station near the Duomo?", /stazione/i, "Duomo"],
    ["en-fr", "Where is the train station near the Eiffel Tower?", /gare/i, "Eiffel"],
  ];
  const timings = {};
  for (const [dir, text, re, entity] of cases) {
    await page.getByTestId("direction-select").selectOption(dir);
    await page.getByTestId("source-text").fill(text);
    const out = page.getByTestId("translation-output");
    const run = async () => {
      const t = Date.now();
      await page.getByTestId("translate-button").click();
      await expect(out).toContainText(re, { timeout: SLOW });
      return (Date.now() - t) / 1000;
    };
    const first = await run();
    const result = (await out.innerText()).trim();
    expect(result.length).toBeGreaterThan(8);
    expect(result.toLowerCase()).not.toContain("undefined");
    expect(result).toContain(entity); // entity masking keeps the proper noun
    // warm: change the text slightly so a cached result cannot be reused
    await page.getByTestId("source-text").fill(text.replace("Where", "Where exactly"));
    const warm = await run();
    timings[dir] = { first_s: +first.toFixed(1), warm_s: +warm.toFixed(1), output: result };
  }
  // go back to the first pair after eviction: must still work
  await page.getByTestId("direction-select").selectOption("en-es");
  await page.getByTestId("source-text").fill("Where is the hotel?");
  const t = Date.now();
  await page.getByTestId("translate-button").click();
  await expect(page.getByTestId("translation-output")).toContainText(/hotel|d[oó]nde/i, { timeout: SLOW });
  timings["en-es (after eviction)"] = { first_s: +((Date.now() - t) / 1000).toFixed(1) };

  console.log("[perf] nltk_worker_ready_s=" + nltkReadyS.toFixed(1));
  console.log("[perf] " + JSON.stringify(timings, null, 1));
  const models = new Set(audit.inside.map((u) => new URL(u).pathname.match(/^\/models\/Xenova\/(opus-mt-[a-z-]+)\//)?.[1]).filter(Boolean));
  console.log("[perf] model dirs requested: " + [...models].join(", "));
  console.log("[perf] failed requests: " + JSON.stringify(failed));
  expect(errors, errors.join("\n")).toEqual([]);
});
