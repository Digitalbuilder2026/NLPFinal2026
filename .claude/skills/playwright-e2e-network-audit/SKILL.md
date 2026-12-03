---
name: playwright-e2e-network-audit
description: "Playwright end-to-end tests for the four pages and the audit that the live site makes no requests outside its own origin. Use when testing the deployed or preview site."
metadata:
  roster-code: F6
  owners: [qa-engineer]
  shared-with: [pyodide-engineer, frontend-engineer]
---

# Playwright E2E and network audit (F6)

**Owner (accountable):** `qa-engineer`
**Shared with (working competence):** `pyodide-engineer`, `frontend-engineer`

- Record every request: `page.on("request", r => urls.push(r.url()))`; assert every URL's origin equals the site origin (Definition of Done #2).
- Optionally block third-party hosts with `context.route` to prove the app still works.
- Cover: translate in all six directions, tone warning, entity highlight, phrasebook search, charts render, keyboard-only flow.
- Run against the Netlify deploy preview URL; generous timeouts for first model load.
- Disable service workers (`serviceWorkers: "block"`) if network events go missing.
- Reference: `knowledge/qa-engineer/02-playwright-network-audit.md` · https://playwright.dev/docs/network
