---
name: netlify-platform-limits
description: "What Netlify can and cannot run: build image (Ubuntu 24.04, Python via PYTHON_VERSION), Functions are TS/JS/Go only (no Python), 60 s sync function limit, default 15-minute build timeout, free-plan credits. Use before any design decision."
metadata:
  roster-code: F2
  owners: [netlify-build-engineer]
  shared-with: [orchestrator, mt-engineer]
---

# Netlify platform limits (F2)

**Owner (accountable):** `netlify-build-engineer`
**Shared with (working competence):** `orchestrator`, `mt-engineer`

- Build image: Ubuntu 24.04 (Noble); Python 3.x default, any official version via PYTHON_VERSION / runtime.txt / Pipfile; pip and Pipenv available.
- Netlify Functions: TypeScript, JavaScript, Go only. No Python. (Not used in this project.)
- Build time limit: 15 minutes by default (support can raise it). Keep the build well under it.
- Static file sizes: verify large ONNX files deploy (spike in week 1).
- Free plan is credit-based: builds and bandwidth consume credits.
- Reference: `knowledge/netlify-build-engineer/01-build-image-python.md`, `04-functions-and-limits.md` · https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
