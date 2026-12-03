---
name: pyodide-runtime
description: "Pyodide in the browser: self-hosted loadPyodide/indexURL, loadPackage('nltk'), micropip, virtual file system (pyodide.FS), Python<->JS conversion. Use for anything that runs Python in the browser."
metadata:
  roster-code: D1
  owners: [pyodide-engineer]
  shared-with: [nltk-expert]
---

# Pyodide runtime (D1)

**Owner (accountable):** `pyodide-engineer`
**Shared with (working competence):** `nltk-expert`

- `loadPyodide({ indexURL })` then `await pyodide.loadPackage("nltk")` (official package; also loads its deps from the lockfile).
- NO CDN: docs default to cdn.jsdelivr.net. This project must self-host the Pyodide files (pyodide.mjs, pyodide.asm.mjs/.wasm, python_stdlib.zip, pyodide-lock.json, needed wheels) under `/pyodide/` on Netlify.
- NLTK data: fetch `/nltk_data/...` from our site, write with `pyodide.FS.mkdirTree` + `pyodide.FS.writeFile`, then `nltk.data.path.append("/nltk_data")`. Don't call `nltk.download()` in the browser.
- MEMFS is lost on reload; rely on HTTP caching of the files instead.
- Reference: `knowledge/pyodide-engineer/01-loading-packages.md`, `03-file-system.md`, `04-self-hosting.md` · https://pyodide.org/en/stable/
