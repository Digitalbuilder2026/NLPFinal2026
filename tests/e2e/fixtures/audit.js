// Shared fixture used by ALL specs: records every request the browser context makes (pages, iframes, dedicated
// workers) and fails the test if any URL's origin differs from the site origin (Definition of Done #2).
// Docs: https://playwright.dev/docs/network , https://playwright.dev/docs/api/class-browsercontext#browser-context-event-request
import { test as base, expect } from "@playwright/test";

const PREFIXES = ["/models/", "/ort/", "/pyodide/", "/nltk_data/", "/data/"];

export function summarize(urls, origin) {
  const counts = Object.fromEntries([...PREFIXES, "(other same-origin)"].map((p) => [p, 0]));
  for (const u of urls) {
    const { pathname } = new URL(u);
    const hit = PREFIXES.find((p) => pathname.startsWith(p));
    counts[hit || "(other same-origin)"]++;
  }
  return `${urls.length} same-origin requests to ${origin}: ` + JSON.stringify(counts);
}

export const test = base.extend({
  audit: [
    async ({ context, baseURL }, use, testInfo) => {
      const origin = new URL(baseURL).origin;
      const inside = [];
      const outside = [];
      context.on("request", (req) => {
        const url = req.url();
        if (url.startsWith("data:") || url.startsWith("blob:") || url.startsWith("about:")) return;
        (new URL(url).origin === origin ? inside : outside).push(url);
      });
      const handle = { inside, outside, origin };
      await use(handle);
      console.log(`[audit] ${testInfo.title}: ${summarize(inside, origin)}`);
      expect(outside, `Requests outside ${origin}:\n${outside.join("\n")}`).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };

// Header navigation helper (hash routing, docs/08 D8).
export async function openPage(page, id) {
  await page.getByTestId(`nav-${id}`).click();
  await expect(page).toHaveURL(new RegExp(`#/${id}`));
}

// Wait until an element's text is non-empty and not just a loading placeholder.
export const SLOW = 110_000;
