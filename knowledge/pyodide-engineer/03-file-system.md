# Pyodide virtual file system

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/file-system.html
- https://pyodide.org/en/stable/usage/api/js-api.html#pyodide.FS
- https://pyodide.org/en/stable/usage/api/js-api.html#pyodide.unpackArchive

- Pyodide uses the Emscripten FS. Default backend is **MEMFS** (in memory, lost on reload).
- `pyodide.FS.mkdirTree(path)`, `pyodide.FS.writeFile(path, Uint8Array|string)`, `pyodide.FS.readFile(path, { encoding: "utf8" })`.
- `pyodide.unpackArchive(buffer, format, { extractDir })` unpacks `zip`/`tar`/`gztar` into the FS (good for shipping `punkt_tab` as one zip).
- Persistence options (IDBFS, `mountNativeFS`) exist but are not needed. HTTP caching of `/nltk_data/*` is enough.
- After writing, tell NLTK: `nltk.data.path.append("/nltk_data")`.
