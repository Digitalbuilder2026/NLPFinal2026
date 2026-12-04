# Self-hosting Pyodide on Netlify (no CDN)

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- https://github.com/pyodide/pyodide/releases
- Update 2026-12-04 (meta-agent W4): project-specific lines below verified against the repo (`scripts/fetch_pyodide.py`, `web/src/nlp-worker.js`, `netlify.toml`) and the W1/W3a measurements; the Pyodide docs themselves were not re-fetched.

- The docs' quickstart loads from `https://cdn.jsdelivr.net/pyodide/...`. **That is an outside server and is forbidden here.**
- Download a release from GitHub releases in the Netlify build (`scripts/fetch_pyodide.py`; plan D3 split the old `fetch_assets.py`) and copy into `web/public/pyodide/`:
  - core: `pyodide.mjs` (or `pyodide.js`), `pyodide.asm.mjs`/`.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`
  - package wheels we load: `nltk-*.whl` and its dependencies (read them from `pyodide-lock.json`; the shipped set is nltk 3.9.4 + regex, sha-checked).
- The `pyodide-core-<ver>.tar.bz2` archive has only the core files. Add individual wheels from the full distribution (~337 MB tarball, cached in `.cache/pyodide`).
- Hosting requirements from the docs: serve `.wasm` as `application/wasm`; files must be same-origin or CORS-enabled (same-origin here).
- Pin the version in one place: `PYODIDE_VERSION = "314.0.8"` in `scripts/fetch_pyodide.py`. The runtime `indexURL` is the **unversioned** `/pyodide/`.
- Because the path is unversioned, the cache header is `Cache-Control: public, max-age=604800, must-revalidate` (plan D7, R8 #5), **not** `immutable`. Use `immutable` only if the path ever becomes versioned (e.g. `/pyodide/<ver>/`).
- Size (measured W1): self-hosted set 14.98 MB; `nltk_data.zip` 594 KiB; Node cold init ≈ 4.4 s; browser "NLTK ready" ≈ 5.4 s (QA W3b).
