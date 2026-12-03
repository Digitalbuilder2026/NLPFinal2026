# (Stretch) spaCy in Pyodide

**Sources (official docs, retrieved Dec 2026):**
- https://github.com/liu-nlp/spacy-pyodide
- https://pyodide.org/en/stable/development/building-packages.html
- docs/05-netlify-architecture.md §4

- spaCy is not an official Pyodide package (compiled deps: thinc, blis, cymem, preshed, murmurhash, srsly).
- `liu-nlp/spacy-pyodide` publishes unofficial wasm wheels for spaCy **3.7.5** built for the **2024 Pyodide ABI** (CPython 3.12). They do not match Pyodide 314.x.
- If attempted: separate worker with a separately self-hosted older Pyodide, `micropip.install()` from **our own** `/wheels/` URLs only, plus the `en_core_web_sm` 3.7.x wheel. Feature-flagged as experimental.
- Core features must never depend on it. ORC must approve and time-box it.
