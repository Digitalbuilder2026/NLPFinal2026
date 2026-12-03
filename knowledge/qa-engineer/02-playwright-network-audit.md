# Playwright E2E and the outside-request audit

**Sources (official docs, retrieved Dec 2026):**
- https://playwright.dev/docs/network
- https://playwright.dev/docs/api/class-page#page-event-request
- https://playwright.dev/docs/test-configuration

```ts
import { test, expect } from "@playwright/test";
test("no requests leave the site origin", async ({ page, baseURL }) => {
  const outside: string[] = [];
  page.on("request", (r) => { if (new URL(r.url()).origin !== new URL(baseURL!).origin) outside.push(r.url()); });
  await page.goto("/");
  await page.getByLabel("Direction").selectOption("en-es");
  await page.getByLabel("Text to translate").fill("Where is La Rambla?");
  await page.getByRole("button", { name: "Translate" }).click();
  await expect(page.getByTestId("translation")).toContainText("La Rambla", { timeout: 90_000 });
  expect(outside).toEqual([]);
});
```
- Network events: `page.on("request")`, `page.on("response")`, `page.on("requestfailed")`. Worker requests also appear (check `request.frame()`/worker events if not).
- `context.route("**/*", route => ...)` can **block** any non-origin request (`route.abort()`) to prove the app still works.
- Service workers can hide requests: set `serviceWorkers: "block"` in the test config.
- Run against the deploy-preview URL (`baseURL` from env). Use `--trace off` normally; `--trace on` to debug a failure.
- E2E coverage: 6 directions, tone warning, entity highlight, phrasebook search, charts render, keyboard-only flow.
