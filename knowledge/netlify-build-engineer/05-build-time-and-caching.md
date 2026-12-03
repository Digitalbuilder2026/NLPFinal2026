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

## Update 2026-12-03 (W1, Bruno)
- Implemented as a local plugin `netlify/plugins/build-cache/` (manifest.yml + index.js, `[[plugins]] package = "./netlify/plugins/build-cache"`), not `netlify-plugin-cache`. `utils.cache.restore(path)` in `onPreBuild`, `utils.cache.save(path, {digests})` in `onPostBuild` (and `onError`). Per `@netlify/cache-utils` README: restore is a no-op if the path already exists locally or is not cached; save is a no-op if the directory is missing. Source: https://www.npmjs.com/package/@netlify/cache-utils (read via search snippets; docs.netlify.com was unreachable from the container, so the "no install step for local plugins" claim is UNVERIFIED against the live docs page).
- Credits (search snippets, conflicting): free plan 300 credits/month, production deploy 15 credits, preview/branch deploys free, bandwidth 20 credits/GB per current docs (older changelog said 10). https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/
- Build timeout default 15 min (support guide, raised only by support). https://answers.netlify.com/t/support-guide-how-to-use-the-api-to-increase-your-sites-build-time-limit/52805
