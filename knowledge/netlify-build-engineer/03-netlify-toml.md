# netlify.toml reference for this project

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/configure-builds/file-based-configuration/
- https://docs.netlify.com/manage/routing/headers/

- `netlify.toml` lives in the repo base directory. Settings in it **override** UI settings.
- Sections: `[build]` (`base`, `command`, `publish`, `environment`, `ignore`), `[context.*]`, `[[headers]]`, `[[redirects]]`, `[[plugins]]`, `[functions]`, `[dev]`, `processing`.
- `[build]` and `[[plugins]]` are **context-aware**: `[context.production]`, `[context.deploy-preview]`, `[context.branch-deploy]`, `[context.<branchname>]`. `[[headers]]`/`[[redirects]]` are not.
```toml
[build]
  command = "bash scripts/netlify_build.sh"
  publish = "web/dist"
  environment = { PYTHON_VERSION = "3.12", NODE_VERSION = "22" }

[[headers]]
  for = "/models/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
[[headers]]
  for = "/pyodide/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
[[headers]]
  for = "/ort/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
```
- Prefer a `scripts/netlify_build.sh` with `set -euo pipefail` and per-stage timing over a long one-line `command`.
- Doc 07's sketch uses `NODE_VERSION = "20"`; Node 20 is end-of-life in 2026, so propose 22 (or the current LTS) to the orchestrator.
