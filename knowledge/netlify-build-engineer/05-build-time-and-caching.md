# Build time, caching and reproducibility

**Sources (official docs, retrieved Dec 2026):**
- https://docs.netlify.com/build/configure-builds/manage-dependencies/#dependency-cache
- https://github.com/jakejarvis/netlify-plugin-cache
- https://docs.netlify.com/build/build-plugins/
- https://docs.netlify.com/manage/routing/headers/
- Update 2026-12-04 (meta-agent W4): docs.netlify.com was unreachable from the container (DNS blocked). The "Current state" section is **verified against the repo** (`netlify.toml`, `netlify/plugins/build-cache/index.js`, `scripts/netlify_build.sh` at commit e00a736) and the W3a measurements, not the live Netlify docs. Re-check the docs links on the first real deploy.

## Current state (supersedes the original sketch below)
- Pipeline (`scripts/netlify_build.sh`): `fetch_nltk_data` → `data.sample_reviews` → `data.fetch_tatoeba` → `build_nlp` → `translate_phrasebook` → `build_lemmas` → `evaluate`; `fetch_models` and `fetch_pyodide` run in the background; then `pytest tests/test_contracts.py` (gate) → `npm ci` (skipped locally when `web/node_modules/.npm-ci.sha256` matches the lockfile + Node major) → `npm run build` (prebuild `copy-ort.mjs`). There is **no** `fetch_assets.py` (split per plan D3).
- `HF_HOME` is `.cache/huggingface` (not `.cache/hf`).
- **Slimmer HF cache:** the local plugin caches only `.cache/huggingface/hub/datasets--Dricz--515k-Hotel-Reviews-In-Europe` and the six `models--Helsinki-NLP--opus-mt-*` dirs, not the whole `.cache/huggingface`, because the Xenova snapshots (~700 MB) duplicate `web/public/models`, which is cached itself and short-circuits `fetch_models` through its `.revision` stamp. Other cached paths: `.cache/{pip,nltk_data,mt,eval,pyodide}`, `web/public/{models,pyodide}`. Digests invalidate entries when pins change (`requirements.txt`, `sample_reviews.py`, `fetch_models.py`/`marian.py`, `fetch_pyodide.py`). Override with `BUILD_CACHE_PATHS`, disable with `BUILD_CACHE_DISABLE=1`.
- **Cache headers on unversioned paths revalidate.** `/models/*`, `/pyodide/*`, `/ort/*`, `/nltk_data/*` keep the same URL across version bumps, so they use `Cache-Control: public, max-age=604800, must-revalidate`; `immutable` (1 year) is only for content-hashed `/assets/*`; `/data/*` is `max-age=300` (plan D7, R8 #5). Do not copy the old `immutable` lines from note 03 or doc 07's sketch.
- Every step is idempotent with a content stamp (`build_lemmas` and `evaluate` gained stamps in W3b/W3c) and prints `[step] done in Ns`; the script prints a timing table.
- Measured (W3a, local, warm download caches): `--fresh` 91 s, rerun 47 s; session-2 cached rebuild 27 s. Cold single steps: `translate_phrasebook` 291 s, `evaluate` 243 s. Estimate on Netlify: first cold build ≈ 11 min compute + 1–3 min downloads (limit 15 min); 3–5 min with caches. Unverified until the first real deploy log.
- `.cache/pip` is probably useless on Netlify because the automatic `requirements.txt` install runs before plugins (R8 #9) — check the first build log.

## Original sketch (2026-12-03, kept for history)
- Cache heavy downloads between builds with `netlify-plugin-cache` or `utils.cache` directly; skip a step when its outputs exist and its inputs' hash is unchanged.
- Pins: requirements (`==`), spaCy model wheels, HF `revision`, `PYODIDE_VERSION`, Transformers.js version in `package-lock.json`, `SEED`.

## Update 2026-12-03 (W1, Bruno)
- Implemented as a local plugin `netlify/plugins/build-cache/` (manifest.yml + index.js, `[[plugins]] package = "./netlify/plugins/build-cache"`), not `netlify-plugin-cache`. `utils.cache.restore(path)` in `onPreBuild`, `utils.cache.save(path, {digests})` in `onPostBuild` (and `onError`). Per `@netlify/cache-utils` README: restore is a no-op if the path already exists locally or is not cached; save is a no-op if the directory is missing. Source: https://www.npmjs.com/package/@netlify/cache-utils (read via search snippets; docs.netlify.com was unreachable from the container, so the "no install step for local plugins" claim is UNVERIFIED against the live docs page).
- Credits (search snippets, conflicting): free plan 300 credits/month, production deploy 15 credits, preview/branch deploys free, bandwidth 20 credits/GB per current docs (older changelog said 10). https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/
- Build timeout default 15 min (support guide, raised only by support). https://answers.netlify.com/t/support-guide-how-to-use-the-api-to-increase-your-sites-build-time-limit/52805
