---
name: browser-performance
description: "Load-time and memory performance in the browser: lazy loading, warm-up, caching headers, progress indicators, measuring first translation time. Use when the app feels slow or before release."
metadata:
  roster-code: D4
  owners: [pyodide-engineer, frontend-engineer]
  shared-with: [mt-engineer, netlify-build-engineer, qa-engineer]
---

# Browser performance (D4)

**Owner (accountable):** `pyodide-engineer`, `frontend-engineer`
**Shared with (working competence):** `mt-engineer`, `netlify-build-engineer`, `qa-engineer`

- Budget: Pyodide + NLTK ready < 10 s, first translation of a pair < 15 s, warm translation < 3 s on a typical laptop.
- Lazy-load each MT pair on selection; warm the default pair (EN→ES) after first paint.
- Long-lived `Cache-Control: public, max-age=31536000, immutable` for `/models/*`, `/pyodide/*`, `/nltk_data/*` (set by BUILD in netlify.toml).
- Always show progress (model %, "Loading Python…"); never freeze the UI thread.
- Measure with Performance API marks and record results in the report.
- Reference: `knowledge/pyodide-engineer/05-performance.md`
