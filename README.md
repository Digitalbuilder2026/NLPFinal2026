# NLPFinal2026 - Traveler Translator (NLTK + spaCy, all on Netlify)

A text translator for English-speaking travelers: **EN<->ES, EN<->IT, EN<->FR**. It is an NLP final exam project that uses **both NLTK and spaCy**.

- **spaCy runs at build time.** The Netlify build reads a sample of the 515K European hotel reviews (Barcelona, Milan, Paris), runs spaCy (`en/es/it/fr_core_news_sm`) and writes JSON and SVG files (gazetteer, lemmas, phrasebook, insights, parse diagrams).
- **NLTK runs live in the browser** through Pyodide in a Web Worker (sentence and word tokenizing, VADER tone, stopwords).
- **Translation runs in the browser** with Transformers.js and OPUS-MT ONNX models served from this site.
- **No outside servers at runtime.** No Netlify Functions, no Hugging Face API or Spaces, no CDNs. Downloads (pip, Hugging Face Hub, NLTK data, Pyodide) happen only during the build.
- Android/mobile packaging is **out of scope**.

Architecture: [docs/07-all-netlify-exam-architecture.md](docs/07-all-netlify-exam-architecture.md) (binding). Build plan and interfaces: [docs/08-build-plan.md](docs/08-build-plan.md). Live site: the Resources page (header and footer links) lists every source, library and doc used.

## Repo layout

```
README.md  CLAUDE.md  netlify.toml  requirements.txt  pytest.ini
docs/                     research, architecture (07), build plan (08), reviews
schemas/                  JSON schemas for every file under web/public/data/
scripts/                  build pipeline (Python, build time only)
  netlify_build.sh          one-command build, prints a timing table
  data/  nlp/  mt/  eval/   sampling, NLTK/spaCy parts, MarianMT + masking, test sets
  data/DATASETS.md          datasets, licenses, revisions
netlify/plugins/build-cache/  local plugin: keeps .cache/ between Netlify builds
web/                      Vite app (vanilla JS); web/dist is the publish dir
tests/                    pytest (Python) and tests/e2e (Playwright, separate npm project)
knowledge/  .claude/      notes and agent definitions for the AI team (not needed to run)
Generated and git-ignored: .cache/ build/ .venv/ web/dist
  web/public/{data,models,pyodide,nltk_data,ort}
```

### Build pipeline

```
fetch_nltk_data --+
sample_reviews ---+--> build_nlp (NLTK + spaCy) --> gazetteer.json, insights.json, svg/*.svg
fetch_tatoeba ----+            |
                               v
            translate_phrasebook (MarianMT) --> phrasebook.json --> build_lemmas --> lemmas_{en,es,it,fr}.json
            evaluate (BLEU, VADER, masking ablation) --> eval.json
fetch_models (ONNX) --> web/public/models/      fetch_pyodide --> web/public/pyodide/   (background, parallel)
pytest tests/test_contracts.py (gate) --> npm ci --> copy-ort --> vite build --> web/dist
```

## Run locally

Prerequisites: **Python 3.12**, **Node 22 / npm 10**, about **3 GB free disk** (Hugging Face cache about 2.6 GB, plus 750 MB of built assets in `web/dist`), internet for the first run.

```bash
git clone https://github.com/Digitalbuilder2026/NLPFinal2026.git
cd NLPFinal2026
bash scripts/netlify_build.sh          # creates .venv, installs requirements.txt, runs the whole pipeline
npm --prefix web run preview           # serves web/dist
# open http://127.0.0.1:4173
```

What to expect (measured on a 4-CPU, 15 GB box, exit 0 on both runs):

| Run | Time |
|---|---|
| First run, empty `.cache/` | downloads (about 2.6 GB of models and datasets, plus pip) add a few minutes; compute about 11 minutes cold, mostly MarianMT for the phrasebook (about 290 s) and the evaluation (about 240 s) |
| Run with warm `.cache/`, `--fresh` (regenerate all outputs) | about 90 s |
| Rerun with nothing changed | about 47 s (the lemma and evaluation steps do not skip yet) |

Useful flags: `--skip-python` (only `npm ci` and Vite), `--only <step>` (one step, for example `--only npm_ci`), `--fresh` (delete generated assets, keep `.cache/`). Steps are idempotent. `npm ci` is skipped when `web/node_modules` matches the hash of `web/package-lock.json`.

Tests:

```bash
.venv/bin/python -m pytest -q          # fast Python tests (the network/model tests are marked slow)
npm --prefix tests/e2e ci
npx --prefix tests/e2e playwright install chromium   # on your own machine, once
npm --prefix tests/e2e test            # Playwright E2E + "no off-origin requests" audit; needs web/dist built first
```

`npm --prefix tests/e2e run list` shows the 24 tests. Set `PW_CHROMIUM_PATH=/path/to/chrome` to use an existing Chromium, or `BASE_URL=https://<deploy-preview>.netlify.app` to test a deployed site (no local server is started then).

Fast UI-only dev loop (small fixture data, no Python, no models):

```bash
npm --prefix web ci
npm --prefix web run fixtures
npm --prefix web run dev               # Vite dev server
```

Do not run `fixtures` before a real build you want to keep: it writes into `web/public/data/`.

## Deploy to Netlify (step by step)

Steps marked "Netlify only" cannot be run locally.

1. **Push** the repo to GitHub (production branch: `main`).
2. In Netlify: **Add new project -> Import an existing project -> GitHub**, choose this repository and the `main` branch.
3. **Leave the build settings empty.** `netlify.toml` supplies everything: build command `bash scripts/netlify_build.sh`, publish directory `web/dist`, `PYTHON_VERSION = 3.12`, `NODE_VERSION = 22`, the cache plugin and the headers. (Values in `netlify.toml` override the UI.)
4. **Optional but recommended: add `HF_TOKEN`.** The BLEU evaluation uses Tatoeba sentence pairs from the gated dataset `Helsinki-NLP/tatoeba_mt`.
   1. Open https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt while logged in and accept the terms.
   2. Create a **read** token at https://huggingface.co/settings/tokens.
   3. In Netlify: **Project configuration -> Environment variables -> Add a variable**, key `HF_TOKEN`, mark it **Contains secret values**, scope **Builds** only. Never commit it or paste it in a log.
   4. Without `HF_TOKEN` the build still succeeds: BLEU then uses the hand-written traveler pairs in `scripts/eval/traveler_pairs.json` and `eval.json` says so in its `notes`.
5. **Trigger a deploy** (push to `main`, or Deploys -> Trigger deploy). Netlify only.
6. **Read the deploy log.** At the end, `netlify_build.sh` prints a timing table (`== timing summary`) with one line per step and a total. Target: under 10 minutes; Netlify's default build timeout is 15 minutes. Netlify only.
7. **Check the site.** Open the `*.netlify.app` URL, open DevTools -> Network, use all four pages and translate once, then confirm that **every request goes to the site's own origin** (filter by "Domain"). The same check is automated in `tests/e2e` (`BASE_URL=<site> npm --prefix tests/e2e test`).
8. **Deploy previews:** every pull request gets a preview deploy that runs the same pipeline. **Production deploys** come from `main` only.

If you already created the project, steps 2 to 4 are done once; later you only push.

## Environment variables

| Name | Default | Where | Meaning |
|---|---|---|---|
| `HF_TOKEN` | unset | Netlify secret, build scope (or your shell locally) | Access to the gated Tatoeba dataset. Build only; never sent to the browser. |
| `SAMPLE_PER_CITY` | `3000` | optional | Reviews sampled per city (Barcelona, Milan, Paris). Lower it to shorten the build. |
| `SEED` | `2026` | optional | Random seed for sampling and evaluation (reproducible output). |
| `EVAL_MAX_PAIRS` | `200` | optional | Max sentence pairs per direction for BLEU. Lower it to shorten the build. |
| `HF_HOME`, `NLTK_DATA`, `PIP_CACHE_DIR` | under `.cache/` | optional | Cache locations (kept between Netlify builds by the plugin). |
| `BUILD_CACHE_DISABLE` | unset | optional | Set to `1` to turn the Netlify cache plugin off. |

Set them locally as `SAMPLE_PER_CITY=1000 bash scripts/netlify_build.sh`, or in Netlify under Environment variables (no code change needed).

## Size, bandwidth and time risks

Measured values (build of 2026-12-03):

| Item | Size |
|---|---|
| `web/dist` total | about 747 MB |
| OPUS-MT models, 12 quantized (q8) ONNX files | 705 MB on disk (about 738 MB with tokenizers as measured by the MT engineer); largest single file 68.1 MB (it-en decoder) |
| One language pair | 108 to 131 MB: en-es 114, es-en 114, en-fr 108, fr-en 108, en-it 131, it-en 131 |
| ONNX Runtime WASM (`/ort/`, once) | 26 MB |
| Pyodide (`/pyodide/`, once) | 15 MB |
| JSON/SVG data, app, nltk_data | about 1.2 MB, 0.6 MB, 0.6 MB |

- **First visit per direction:** the page downloads only the selected pair: about 108 to 131 MB, plus 26 MB ORT and 15 MB Pyodide once (about 150 to 175 MB for the first translation). Models are lazy-loaded; only quantized files are shipped.
- **Cache headers** (`netlify.toml`): `/assets/*` (content-hashed) `max-age=31536000, immutable`; `/models/*`, `/pyodide/*`, `/ort/*`, `/nltk_data/*` (same URL can change between deploys) `max-age=604800, must-revalidate`; `/data/*` `max-age=300`. `.wasm` is served as `application/wasm`.
- **Build cache:** the local plugin `netlify/plugins/build-cache` restores and saves `.cache/` (Hugging Face models, Pyodide, NLTK data, pip) and the downloaded assets between builds. It is **not verified on a real Netlify deploy yet**; check the first deploy log. Estimates: about 3 to 5 minutes with caches; the first cold build about 11 minutes of compute plus 1 to 3 minutes of downloads (under the 15-minute limit).
- **Netlify limits and credits** (free plan, credit-based; the docs pages could not be opened from our build container, so these figures come from the review R8 and the W1 research. Re-check them in your account):
  - Free plan: **300 credits per month**. A **production deploy costs about 15 credits**. **Bandwidth costs about 20 credits per GB.** Deploy previews are reported as free. Source: https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/ and https://www.netlify.com/pricing/ (older material says 10 credits per GB; see [docs/reviews/R8-compliance-by-meta.md](docs/reviews/R8-compliance-by-meta.md), finding 7).
  - **Budget:** one visitor who tries one pair downloads about 0.17 GB, which is about 3.4 credits. A "full session" with all six pairs is about 0.75 GB, which is about 15 credits, so **about 20 full sessions per month** if you make no deploys; each production deploy takes 15 credits away. Repeat visits within 7 days are served from the browser cache (conditional requests only).
  - Plan for the exam: deploy `main` sparingly, use deploy previews and the local build for testing, and avoid sharing the link widely before grading. When credits run out, the project can pause until the next cycle.
  - Build time limit: 15 minutes by default (only Netlify support can raise it). https://docs.netlify.com/build/configure-builds/overview/
  - Netlify Functions are not used (they cannot run Python anyway). https://docs.netlify.com/build/functions/overview/
  - Per-file and per-deploy size limits for static files were not confirmed in the docs; the first real deploy is the test.
- **Fallbacks if a limit is hit** (in this order): lower `SAMPLE_PER_CITY` and `EVAL_MAX_PAIRS` in Netlify env vars; ship fewer language pairs; turn off the cache plugin only if it breaks the build (`BUILD_CACHE_DISABLE=1`); last resort, commit pre-generated JSON produced by our own scripts (document it).

## Data and licenses

Datasets, revisions, cleaning and licenses: [scripts/data/DATASETS.md](scripts/data/DATASETS.md). Summary:

- 515K Hotel Reviews Data in Europe (Booking.com reviews; Hugging Face mirror card says Apache-2.0, Kaggle page lists CC0). The site ships aggregates only, never raw review text.
- Tatoeba sentence pairs (CC BY 2.0), used only for BLEU.
- OPUS-MT models (Helsinki-NLP, Apache-2.0; ONNX conversions by Xenova), spaCy models (en MIT, es/it/fr under their model licenses), NLTK data and VADER lexicon (MIT).
- Credits and licenses are also listed on the Evaluation page of the site.

## More

- Resources page of the app (header and footer links): every library, dataset, doc and the source repo.
- Docs: [07 architecture](docs/07-all-netlify-exam-architecture.md), [08 build plan](docs/08-build-plan.md), [08 build status](docs/08-build-status.md), [reviews](docs/reviews/).
- Source: https://github.com/Digitalbuilder2026/NLPFinal2026
- Android/mobile packaging is out of scope.
