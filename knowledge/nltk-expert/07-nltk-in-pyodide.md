# Running NLTK in Pyodide

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/file-system.html

- `nltk` is an **official** Pyodide package (3.9.x in Pyodide 314.0.8). Load it with `await pyodide.loadPackage("nltk")`.
- NLTK data is not included. Fetch from our site and write it into MEMFS:
```js
const buf = new Uint8Array(await (await fetch("/nltk_data/sentiment/vader_lexicon.zip")).arrayBuffer());
pyodide.FS.mkdirTree("/nltk_data/sentiment");
pyodide.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", buf);
await pyodide.runPythonAsync(`import nltk; nltk.data.path.append("/nltk_data")`);
```
- `punkt_tab` is a folder of small files per language. Ship a manifest (`/nltk_data/manifest.json`) listing files so the worker can fetch them all, or ship a zip and unpack with `pyodide.unpackArchive(buffer, "zip", { extractDir: "/nltk_data/tokenizers" })`.
- Python in the worker returns plain dicts/lists. Convert with `.toJs({ dict_converter: Object.fromEntries })` and call `.destroy()` on proxies.
- Owned with `pyodide-engineer` (loading/worker) — NLTK expert owns the Python calls and their correctness.
