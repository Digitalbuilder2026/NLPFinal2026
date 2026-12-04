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

# Hashed Vite output only:
[[headers]]
  for = "/assets/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
# Unversioned paths (same URL across version bumps): revalidate. Same block for /pyodide/*, /ort/*, /nltk_data/*.
[[headers]]
  for = "/models/*"
  [headers.values]
    Cache-Control = "public, max-age=604800, must-revalidate"
```
- Update 2026-12-04 (meta-agent W4): the original example put `immutable` on `/models/*`, `/pyodide/*`, `/ort/*`. Those paths are not versioned, so a version bump would be served stale for a year. Orchestrator decision (plan D7, review R8 #5) and the shipped `netlify.toml`: `immutable` only on `/assets/*`. Verified against the repo's `netlify.toml`; docs.netlify.com was unreachable from the container.
- Prefer a `scripts/netlify_build.sh` with `set -euo pipefail` and per-stage timing over a long one-line `command`.
- Node is pinned to **22** in two places: `.nvmrc` in the repo root (read by Netlify now) and `NODE_VERSION = "22"` in the doc 07 `netlify.toml` sketch. Keep them the same; an env var or file overrides the Netlify UI setting.
