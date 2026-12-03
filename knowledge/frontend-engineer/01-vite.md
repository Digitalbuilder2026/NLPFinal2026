# Vite essentials for this app

**Sources (official docs, retrieved Dec 2026):**
- https://vite.dev/guide/assets
- https://vite.dev/guide/assets#the-public-directory
- https://vite.dev/guide/features#web-workers
- https://vite.dev/guide/features#json
- https://vite.dev/guide/build

- **public/ directory:** files in `web/public/` are served at `/` during dev and copied to `web/dist/` as-is (no hashing). Reference them with absolute paths (`/data/phrasebook.json`). Do not import them from JS.
  Our build writes `data/`, `models/`, `nltk_data/`, `pyodide/`, `ort/` into `web/public/` (git-ignored).
- **Web Workers:** `new Worker(new URL("./nlp-worker.js", import.meta.url), { type: "module" })` (recommended) or `import MyWorker from "./worker.js?worker"`; `?worker&inline` inlines it as base64 (not needed).
- **JSON:** `import data from "./x.json"` and named imports (`import { field } from "./x.json"`) work for small, bundled config. Fetch large build data at runtime instead.
- **Static asset imports:** `import url from "./img.png"` returns a hashed URL. `?url`, `?raw` suffixes are available.
- Build: `vite build` → `dist/`. In this repo: `npm --prefix web run build` → `web/dist` (Netlify publish dir). `base` stays `/`.
