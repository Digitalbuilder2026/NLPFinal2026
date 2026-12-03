import { test, expect } from "@playwright/test";
test("dbg", async ({ page }) => {
  test.setTimeout(200000);
  const t0 = Date.now(); const ts=()=>((Date.now()-t0)/1000).toFixed(1);
  page.on("requestfailed", r => console.log(ts(), "FAILED", r.url().slice(-90), r.failure()?.errorText));
  page.on("response", r => { if (r.url().includes("opus-mt-en-it")||r.status()>=400) console.log(ts(), "RESP", r.status(), r.url().slice(-80), r.headers()["content-length"]); });
  page.on("console", m => console.log(ts(), "CONSOLE", m.type(), m.text().slice(0,300)));
  page.on("pageerror", e => console.log(ts(), "PAGEERR", e.message));
  await page.goto("/#/translate");
  await expect(page.getByTestId("nlp-status")).toContainText(/ready/i, { timeout: 100000 });
  for (const [d,t] of [["en-es","Where is the train station near La Rambla?"],["en-it","Where is the train station near the Duomo?"]]) {
    await page.getByTestId("direction-select").selectOption(d);
    await page.getByTestId("source-text").fill(t);
    await page.getByTestId("translate-button").click();
    console.log(ts(), "clicked", d);
    await page.waitForTimeout(d==="en-es"?8000:30000);
    console.log(ts(), d, JSON.stringify(await page.getByTestId("translation-output").innerText()));
  }
});
