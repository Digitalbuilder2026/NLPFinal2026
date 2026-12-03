---
name: web-workers-messaging
description: "Module Web Workers and promise-based request/response messaging for Pyodide and Transformers.js. Use when moving heavy work off the UI thread."
metadata:
  roster-code: D2
  owners: [pyodide-engineer]
  shared-with: [mt-engineer, frontend-engineer]
---

# Web Workers and message passing (D2)

**Owner (accountable):** `pyodide-engineer`
**Shared with (working competence):** `mt-engineer`, `frontend-engineer`

- Pyodide requires a module worker: `new Worker(new URL("./nlp-worker.js", import.meta.url), { type: "module" })` (Vite bundles it).
- Message protocol: `{ id, type, payload }` → `{ id, ok, result | error }`; one listener resolves by id.
- Send progress messages (`type: "progress"`) so the UI can show loading state.
- Workers can't touch the DOM; keep all DOM work in the page.
- Reference: `knowledge/pyodide-engineer/02-web-worker.md` · https://pyodide.org/en/stable/usage/webworker.html
