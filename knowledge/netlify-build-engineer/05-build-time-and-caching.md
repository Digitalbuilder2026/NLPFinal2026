# Build time, caching and reproducibility

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/configure-builds/manage-dependencies/#dependency-cache
- https://github.com/jakejarvis/netlify-plugin-cache
- https://docs.netlify.com/build/build-plugins/

- Pipeline order: pip install → `build_nlp.py` (NLTK + spaCy) → `translate_phrasebook.py` (MarianMT) → `fetch_assets.py` (ONNX, NLTK data, Pyodide, ORT wasm) → `npm ci` → `vite build`.
- Cache heavy downloads between builds with `netlify-plugin-cache` (`[[plugins]] package = "netlify-plugin-cache"`, `inputs.paths = [".cache/hf", ".cache/pyodide"]`) and point `HF_HOME` at `.cache/hf`. Build plugins can also use `utils.cache` directly.
- Skip a step when its outputs exist and its inputs' hash is unchanged (write `web/public/data/.build-hash`).
- Pins: requirements (`==`), spaCy model wheels, HF `revision`, `PYODIDE_VERSION`, Transformers.js version in `package-lock.json`, `SEED`.
- Print a timing table at the end of every build.
