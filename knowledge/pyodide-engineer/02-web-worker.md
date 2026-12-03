# Pyodide in a Web Worker

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/webworker.html
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers

Pattern from the Pyodide docs, adapted to a module worker and our own origin:
```js
// web/src/nlp-worker.js  (module worker)
import { loadPyodide } from "/pyodide/pyodide.mjs";
const ready = (async () => {
  const py = await loadPyodide({ indexURL: "/pyodide/" });
  await py.loadPackage("nltk");
  await writeNltkData(py);          // fetch /nltk_data/* -> py.FS
  await py.runPythonAsync(SETUP_PY); // imports, SentimentIntensityAnalyzer()
  return py;
})();
self.onmessage = async ({ data: { id, type, payload } }) => {
  const py = await ready;
  try { const result = await handlers[type](py, payload); self.postMessage({ id, ok: true, result }); }
  catch (e) { self.postMessage({ id, ok: false, error: String(e) }); }
};
```
```js
// main thread
const worker = new Worker(new URL("./nlp-worker.js", import.meta.url), { type: "module" });
```
- Pass data as JSON-compatible values. Do not pass PyProxies across `postMessage`.
- Pass user text through `globals` (or `pyodide.globals.set`), **never** by string-concatenating it into Python code.
- Post `{ type: "progress", stage }` messages while loading so the UI can show "Loading Python… / Loading NLTK…".
- Vite note: an absolute import of `/pyodide/pyodide.mjs` from `public/` may need `/* @vite-ignore */` with a dynamic `import()` so Vite does not try to bundle it.
