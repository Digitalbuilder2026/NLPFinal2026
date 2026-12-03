# Pyodide: loading Pyodide and packages

**Sources (official docs, retrieved Dec 2026):**
- https://pyodide.org/en/stable/usage/quickstart.html
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/api/js-api.html

```js
import { loadPyodide } from "/pyodide/pyodide.mjs";     // self-hosted (see 04)
const pyodide = await loadPyodide({ indexURL: "/pyodide/" });
await pyodide.loadPackage("nltk");                      // resolves deps via pyodide-lock.json
const result = await pyodide.runPythonAsync(code, { globals: ns });
```
- `loadPackage(names)` loads packages built into the distribution (listed in `pyodide-lock.json`). It loads dependencies automatically.
- `micropip.install()` installs pure-Python wheels from PyPI or a URL. Do **not** use it here (it would hit PyPI at runtime).
- `pyodide.loadPackagesFromImports(code)` detects imports and loads them. Explicit `loadPackage("nltk")` is clearer.
- Python ↔ JS: `pyodide.globals.get("fn")`, `proxy.toJs({ dict_converter: Object.fromEntries })`, `pyodide.toPy(obj)`; call `.destroy()` on PyProxies you keep.
- Current version at research time: **Pyodide 314.0.8** (new version scheme). `nltk` is in its package list; `spacy` is not.
