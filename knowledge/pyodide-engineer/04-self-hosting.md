# Self-hosting Pyodide on Netlify (no CDN)

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- https://github.com/pyodide/pyodide/releases

- The docs' quickstart loads from `https://cdn.jsdelivr.net/pyodide/...`. **That is an outside server and is forbidden here.**
- Download a release from GitHub releases in the Netlify build (`fetch_assets.py`) and copy into `web/public/pyodide/`:
  - core: `pyodide.mjs` (or `pyodide.js`), `pyodide.asm.mjs`/`.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`
  - package wheels we load: `nltk-*.whl` and its dependencies (`regex`, `click`, `joblib`, `tqdm` … — read them from `pyodide-lock.json`).
- The `pyodide-core-<ver>.tar.bz2` archive has only the core files. Add individual wheels from the full distribution.
- Hosting requirements from the docs: serve `.wasm` as `application/wasm`; files must be same-origin or CORS-enabled (same-origin here).
- Pin the version in one place (`PYODIDE_VERSION` in `fetch_assets.py`) and in the `indexURL` path.
- Size: core ≈ 10 MB + NLTK and deps a few MB. Add `Cache-Control: public, max-age=31536000, immutable` for `/pyodide/*` (versioned path).
