---
name: netlify-configuration
description: "netlify.toml for this project: [build] command/publish, PYTHON_VERSION and NODE_VERSION, [[headers]] for caching, deploy contexts. Use for any Netlify config change."
metadata:
  roster-code: F1
  owners: [netlify-build-engineer]
  shared-with: [orchestrator]
---

# Netlify configuration (F1)

**Owner (accountable):** `netlify-build-engineer`
**Shared with (working competence):** `orchestrator`

- `[build] command = "<python steps> && npm --prefix web ci && npm --prefix web run build"`, `publish = "web/dist"`.
- `environment = { PYTHON_VERSION = "3.12", NODE_VERSION = "22" }` (any official Python via PYTHON_VERSION; or runtime.txt with `x.y`, no trailing newline).
- `[[headers]] for = "/models/*"` etc. with long immutable Cache-Control; `/pyodide/*.wasm` must serve `application/wasm`.
- netlify.toml overrides UI settings; `[build]` is context-aware (`[context.deploy-preview]`).
- No `[functions]` needed: this project has no Netlify Functions.
- Reference: `knowledge/netlify-build-engineer/03-netlify-toml.md` · https://docs.netlify.com/build/configure-builds/file-based-configuration/
