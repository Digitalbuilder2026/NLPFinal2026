# 08 — Build Plan: Traveler Translator (NLTK + spaCy, all on Netlify)

> Owner: `orchestrator` (Atlas). Date: 2026-12-03. Binding architecture: [07](07-all-netlify-exam-architecture.md). Contracts: [`schemas/`](../schemas/).
> This plan is the task board. The main session runs the waves and pastes each `### PROMPT:` block **verbatim** into the named expert. Each prompt stands alone; for shared rules it points to §2 of this file, which every agent must read.

---

## 0. Goal and definition of done

Build the Traveler Translator (EN↔ES, EN↔IT, EN↔FR) so that **one command** (`bash scripts/netlify_build.sh`) produces a deployable `web/dist`, locally and on Netlify, with:

1. Pages: **Translate, Phrasebook, Insights, Evaluation & How it works, Resources**. Resources is linked from the header **and** the footer.
2. All 6 directions translate in the browser from `/models/` (Transformers.js + self-hosted ONNX Runtime WASM in `/ort/`).
3. NLTK runs live in Pyodide (self-hosted `/pyodide/`, `/nltk_data/`): sentence/word tokenize, stopwords, VADER tone warning.
4. spaCy outputs visible: entities (incl. hotel BRANDs, LANDMARKs, TRANSPORT via EntityRuler), noun-chunk aspects with sentiment, lemmas, parse SVGs.
5. Evaluation page shows BLEU per direction, VADER accuracy + confusion matrix, entity-masking ablation.
6. `pytest` passes (contracts + units). Playwright E2E passes, including the **network audit: zero requests to any host other than the site origin**.
7. README with local run + Netlify deploy steps and the size/bandwidth risk. Everything pushed to `main`.

## 1. Decisions (orchestrator-approved)

| # | Decision | Why |
|---|---|---|
| D1 | **Domain mapping.** The request's product-review wording maps to our hotel corpus: *brands* = hotel chains/brands (Hilton, Marriott, NH, Novotel, Ibis, Meliá, Barceló, H10, Mercure, Pullman, …) → EntityRuler label `BRAND`; *products* = landmarks, venues and transport names travelers mention (Sagrada Familia, La Rambla, Duomo, Galleria Vittorio Emanuele II, Eiffel Tower, Louvre, Milano Centrale, Gare de Lyon, Metro …) → labels `LANDMARK` and `TRANSPORT`; dataset hotel names → `HOTEL`; *noun-chunk aspects* = hotel aspects ("breakfast buffet", "air conditioning", "room service", "metro station") scored with VADER. The product stays the traveler translator; the corpus work powers the gazetteer, phrasebook and Insights. | User request + doc 07 |
| D2 | **Contract shape changes vs. doc-07 sketches** (approved, version `1.0.0`): every file is an object with `version` + `generated_at`; city data under `insights.cities`; phrasebook entries under `entries`; lemma map under `entries`; gazetteer labels extended (`BRAND`, `LANDMARK`, `TRANSPORT`, `HOTEL`). Schemas in `schemas/*.schema.json`, canonical examples in `schemas/examples/`. | json-data-contracts rule: every file has version/generated_at |
| D3 | **`fetch_assets.py` is split** into `scripts/fetch_nltk_data.py` (PYO), `scripts/fetch_pyodide.py` (PYO), `scripts/fetch_models.py` (MT), plus `web/scripts/copy-ort.mjs` (MT, runs as npm `prebuild`). One owner per file. | No shared files across agents |
| D4 | Corpus = `Dricz/515k-Hotel-Reviews-In-Europe`, Parquet conversion (`refs/convert/parquet`), cities **Barcelona, Milan, Paris**, `SAMPLE_PER_CITY=3000` default, `SEED=2026`. Score bands: `neg` < 6.0, `pos` ≥ 8.5, else `neu`. | doc 07 step 1 |
| D5 | **Phrasebook** = ~70–90 curated EN seed phrases (`scripts/data/phrases_seed.json`) whose `keywords` are confirmed against NLTK-mined collocations (`source: "collocation:<term>"`), plus ≤ 3 templated phrases per city from top spaCy LANDMARK/TRANSPORT entities (`source: "ner:<entity>"`). Max 120 entries. | doc 07 "collocation-mined phrases", feasible |
| D6 | **No HF_TOKEN → graceful degrade.** `fetch_tatoeba.py` writes `{"skipped": true}`; `evaluate.py` computes BLEU on the hand-written `scripts/eval/traveler_pairs.json` (≥ 50 pairs) and adds a note to `eval.json`. With a token (Netlify), Tatoeba (≤ `EVAL_MAX_PAIRS`=200 per language) is the main BLEU set and traveler BLEU is reported alongside. | User requirement |
| D7 | **Shipped models**: only `onnx/encoder_model_quantized.onnx` + `onnx/decoder_model_merged_quantized.onnx` + tokenizer/config JSON per pair (measured W1: 113–137 MB/pair incl. tokenizer.json, ≈ 738 MB total + 27 MB ORT; amended after R8). Transformers.js loads them with `dtype: "q8"`. Build-time MT for phrasebook/eval uses `Helsinki-NLP/opus-mt-*` (PyTorch CPU) per doc 07. | Verified file sizes. Cache headers on unversioned paths (`/pyodide/`, `/ort/`, `/nltk_data/`, `/models/`) use `public, max-age=604800, must-revalidate`, not `immutable` (R8 #5); `immutable` only on hashed `/assets/*`. |
| D8 | **Frontend**: Vite + vanilla JS, hash routing (`#/translate`, `#/phrasebook`, `#/insights`, `#/evaluation`, `#/resources`), charts as hand-built inline SVG (no chart library, no web fonts, no external images). Parse SVGs shown with `<img src="/data/svg/pNNN.svg">`. | Fewer deps, no CDN risk |
| D9 | **Two Web Workers**: `nlp-worker.js` (Pyodide + NLTK, PYO) and `mt-worker.js` (Transformers.js, MT). The Python code that runs inside Pyodide lives in `web/src/py/nlp_runtime.py` (NLTK owns it). | Clear lanes; UI stays responsive |
| D10 | **Shared working tree, no agent git writes.** Parallel agents share `/home/user/NLPFinal2026`. Agents never run `git add/commit/checkout/stash/reset/push`. The main session commits after each wave, one commit per owner (`git add <owned files>`), on branch `build/traveler-translator`, and merges to `main` at the end. | Parallel safety |
| D11 | **One Python env**: `/home/user/NLPFinal2026/.venv` (Python 3.12), created in W0 by BUILD. Nobody else runs `pip install`; missing deps are requested in the handoff (BUILD adds them in W2). Same for `web/package.json` (frozen after W0 except as listed). | Avoid concurrent installs |

---

## 2. Shared rules for every prompt (all agents read this section)

**Repo:** `/home/user/NLPFinal2026` (shared working tree; other experts are editing other files at the same time).

1. **Step 0:** read every file in your `knowledge/<agent>/` folder, then `CLAUDE.md`, `docs/07-all-netlify-exam-architecture.md`, this file (`docs/08-build-plan.md`, at least §1–§4 and your prompt) and the schemas you produce/consume in `schemas/`. Start your reply with `Knowledge read: …`.
2. **Lane:** write only the files listed for you in §3 for the current wave. Need a change elsewhere? Put it under "Requests to other owners" in your handoff.
3. **No git writes** (no add/commit/checkout/stash/reset/push). The main session commits.
4. **Python:** always `/home/user/NLPFinal2026/.venv/bin/python` (3.12). Run scripts as modules from the repo root: `cd /home/user/NLPFinal2026 && .venv/bin/python -m scripts.<module>`. Run tests with `.venv/bin/python -m pytest tests/<file> -q` from the repo root. Do **not** `pip install` (ask BUILD).
5. **Node:** Node 22 / npm 10. Do not edit `web/package.json` or run `npm install` in `web/` unless your prompt says so.
6. **Environment variables** (defaults in `scripts/common.py`): `HF_HOME=.cache/huggingface`, `NLTK_DATA=.cache/nltk_data`, `SEED=2026`, `SAMPLE_PER_CITY=3000`, `EVAL_MAX_PAIRS=200`, `HF_TOKEN` (optional; absent locally, set on Netlify — never print it, never write it to a file).
7. **Contracts:** every JSON you write under `web/public/data/` must validate against its schema in `schemas/` — use `scripts.common.write_json(path, obj, schema="<name>")`, which validates. Every file has `"version": "1.0.0"` and `"generated_at"` (UTC ISO 8601, `scripts.common.now_iso()`). Round floats: scores/shares 3 decimals, BLEU/chrF 1 decimal, association scores 1 decimal. **No raw review text** in any `web/public` file. Each data file < 1 MB. Contract change = ask the orchestrator (handoff request), don't just do it.
8. **No outside servers at runtime.** Browser code must only fetch same-origin paths (`/models/`, `/ort/`, `/pyodide/`, `/nltk_data/`, `/data/`). Pyodide `indexURL` = `/pyodide/`; Transformers.js `env.allowRemoteModels = false`, `env.localModelPath = "/models/"`, `env.backends.onnx.wasm.wasmPaths` = `"/ort/"` or an object `{mjs, wasm}` whose paths all start with `/ort/` (amended after R8). No CDN, no web fonts, no analytics, no `nltk.download()` or `micropip.install()` at runtime. Downloads (pip, HF Hub, NLTK data, GitHub releases) happen only in build scripts and must be cached under `.cache/`.
9. **Network facts (container, 2026-12-03):** PyPI, npm, GitHub releases, raw.githubusercontent.com, huggingface.co (+ its CDN), download.pytorch.org reachable. `cdn.jsdelivr.net` and `unpkg.com` are **blocked** (and forbidden anyway). Machine: 4 CPUs, 15 GB RAM.
10. **Idempotent build steps:** every build script skips work whose outputs are current (stamp/params check) and accepts `--force`. Print a one-line timing at the end (`[step] done in 12.3s`).
11. **Cite** the official doc URL for every library API you rely on (in code comments where non-obvious and in the handoff).
12. **Tests:** write pytest tests for your Python code in your own test files (listed in §3). Use small inline data or `schemas/examples/*.example.json`; mark tests needing network/models with `@pytest.mark.slow`.
13. **Handoff note** (end of every task, in your final reply; no separate report file):
    ```
    ## Handoff: <agent> <task-id>
    - What changed: …
    - Files: <repo-relative paths>
    - How to verify: <exact commands> → <expected result>
    - Docs cited: <URLs>
    - Open issues / risks: …
    - Requests to other owners: <file> → <owner>: <change>   (or "none")
    - Next owner: …
    ```

### 2.1 Interfaces fixed by this plan (code against these, even if the other side is not written yet)

**`scripts/common.py`** (BUILD, W0)
```python
ROOT: Path; CACHE_DIR = ROOT/".cache"; BUILD_DIR = ROOT/"build"; DATA_OUT = ROOT/"web/public/data"
SCHEMAS_DIR = ROOT/"schemas"; CONTRACT_VERSION = "1.0.0"
CITIES = ["Barcelona", "Milan", "Paris"]; LANGS = ["en", "es", "it", "fr"]
DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"]
def now_iso() -> str                                  # "2026-12-03T12:00:00Z"
def env_int(name: str, default: int) -> int
def read_json(path) -> Any
def write_json(path, obj, schema: str | None = None) -> None   # validates vs schemas/<schema>.schema.json (Draft 2020-12 + FormatChecker), mkdir -p, UTF-8, ensure_ascii=False, compact
def validate(obj, schema: str) -> None                # raises jsonschema.ValidationError
def git_commit() -> str | None                        # $COMMIT_REF or `git rev-parse HEAD`
class Timer:  # with Timer("build_nlp"): ...  -> prints "[build_nlp] done in 12.3s"
```

**`scripts/nlp/nltk_part.py`** (NLTK, W1) — pure functions, no file writes, no downloads.
```python
VADER_POS = 0.05; VADER_NEG = -0.05
LANG_NAMES = {"en": "english", "es": "spanish", "it": "italian", "fr": "french"}
def sentences(text: str, lang: str = "en") -> list[str]
def tokens(text: str, lang: str = "en") -> list[str]
def normalize(toks: list[str], lang: str = "en") -> list[str]      # lower, isalpha, len>=2, not stopword (+ small domain stoplist)
def vader(text: str) -> dict                                        # {"neg","neu","pos","compound"} rounded to 3
def vader_label(compound: float) -> str                             # "pos" | "neu" | "neg"
def city_nltk_block(reviews: list[dict], top_n: int = 30) -> dict   # == insights.cities[c].nltk
def city_vader_block(reviews: list[dict]) -> dict                   # == insights.cities[c].vader
def mine_collocations(reviews: list[dict], top_n: int = 200, min_freq: int = 5) -> list[dict]
    # key_phrase items (term,count,score,measure,n) over ALL cities; used to confirm phrasebook seeds
def corpus_bleu_score(hyps: list[str], refs: list[str] | list[list[str]], lang: str) -> float  # 0–100, 1 dp
def corpus_chrf_score(hyps: list[str], refs: list[str], lang: str) -> float                     # 0–100, 1 dp
```
`reviews` items follow `schemas/sample.schema.json` → `reviews[]`.

**`scripts/nlp/spacy_part.py`** (SPACY, W1) — no file writes except via return values.
```python
MODELS = {"en": "en_core_web_sm", "es": "es_core_news_sm", "it": "it_core_news_sm", "fr": "fr_core_news_sm"}
PATTERNS_PATH = ROOT/"scripts/nlp/entity_patterns.json"
def load(lang: str = "en", with_ruler: bool = True) -> spacy.Language   # EntityRuler added before "ner"
def model_id(nlp) -> str                                                # "en_core_web_sm-3.8.0"
def analyze_corpus(nlp, reviews: list[dict], sentiment_fn: Callable[[str], float],
                   batch_size: int = 256, n_process: int = 1) -> dict
    # -> {"cities": {city: <insights.cities[c].spacy block>}, "entity_counts": {(text,label,city): count}}
def build_gazetteer_entries(entity_counts: dict, reviews: list[dict], min_ner_count: int = 3) -> list[dict]
    # gazetteer entries (schema item shape): ruler patterns (all, count may be 0), NER GPE/LOC/FAC/ORG with count>=min, HOTEL names from reviews
def phrase_info(nlp, text: str) -> dict          # {"lemmas": [...lowercase, no punct], "noun_chunks": [...]}
def dep_svg(nlp, text: str) -> str               # displacy.render(doc, style="dep", jupyter=False, options={"compact": True})
def lexicon(nlp, texts: Iterable[str]) -> dict   # {surface_lower: {"lemma","pos","morph"}} (skip punct/space/digits)
```

**`scripts/mt/marian.py`** and **`scripts/mt/masking.py`** (MT, W1)
```python
# marian.py
MODEL_IDS = {d: f"Helsinki-NLP/opus-mt-{d}" for d in DIRECTIONS}; REVISIONS = {d: "<pinned sha>"}
BROWSER_IDS = {d: f"Xenova/opus-mt-{d}" for d in DIRECTIONS}; BROWSER_REVISIONS = {d: "<pinned sha>"}
def translate(texts: list[str], direction: str, batch_size: int = 16) -> list[str]   # deterministic; disk cache .cache/mt/
def model_label(direction: str) -> str            # "Helsinki-NLP/opus-mt-en-es@<sha>"
# masking.py  (byte-for-byte same behaviour as web/src/entities.js; shared cases in scripts/mt/masking_cases.json)
def find_entities(text: str, entries: list[dict]) -> list[dict]   # [{"text","label","start","end","mask","canonical"?}] longest match over ALL entries (mask:false entries win spans and block shorter mask:true ones; amended W3c), case-insensitive, word boundaries, no overlap; mask() replaces only mask==True spans
def mask(text: str, entries: list[dict]) -> tuple[str, list[dict]]  # ("… XENT0X …", [{"placeholder":"XENT0X","text":…,"label":…}])
def unmask(text: str, mapping: list[dict]) -> tuple[str, bool]      # tolerant of case/spaces (regex XENT\s*(\d+)\s*X, IGNORECASE); ok=False if any placeholder missing/duplicated
def translate_with_masking(texts, direction, entries, translate_fn) -> list[dict]
    # [{"source","masked","output","fallback": bool}] — fallback = re-translate unmasked when unmask fails (same rule as browser)
```

**Browser modules** (FE imports these; FE must tolerate their absence in W1 via `import.meta.glob`, see FE prompt)
```js
// web/src/nlp-client.js (PYO)
export function initNlp({ onProgress } = {}): Promise<void>
export function isNlpReady(): boolean
export function analyze(text, lang): Promise<{lang, sentences:[{text, tokens:[{text, is_stop, is_alpha}]}], vader: {neg,neu,pos,compound} | null}>
export function vader(text): Promise<{neg,neu,pos,compound}>
// web/src/py/nlp_runtime.py (NLTK) — runs inside Pyodide: setup(nltk_data_dir="/nltk_data"); analyze(text, lang) -> dict (shape above); vader(text) -> dict
// web/src/entities.js (MT)
export async function loadGazetteer(url = "/data/gazetteer.json"): Promise<Gazetteer>
export function findEntities(text, gazetteer): [{text,label,start,end,mask,canonical?}]  // same rule as find_entities (amended W3c)
export function mask(text, gazetteer): {masked, mapping:[{placeholder,text,label}]}
export function unmask(text, mapping): {text, ok, missing:[], duplicated:[]}
// web/src/translator.js (MT) — talks to web/src/mt-worker.js
export const DIRECTIONS = ["en-es","es-en","en-it","it-en","en-fr","fr-en"]
export function preload(direction, onProgress?): Promise<void>      // onProgress({status, file, progress, loaded, total})
export function isLoaded(direction): boolean
export function translateSentences(sentences, direction, { mask = true, gazetteer, onProgress } = {}):
  Promise<{ text, sentences:[{source, masked, output, entities:[…], fallback}], ms }>
// web/src/content/evaluation.js (EVAL)
export const method, limitations, credits   // credits: [{name, role, license, url}]
```

**Test ids** (FE adds them; QA tests rely on them): `nav-translate`, `nav-phrasebook`, `nav-insights`, `nav-evaluation`, `nav-resources` (header), `footer-resources`, `footer-github`, `direction-select`, `swap-button`, `source-text`, `char-counter`, `translate-button`, `translation-output`, `mt-status`, `nlp-status`, `analysis-panel`, `vader-score`, `tone-warning`, `entity-highlight` (each protected entity), `word-breakdown`, `phrasebook-match`, `phrasebook-search`, `phrasebook-category`, `phrasebook-entry`, `insights-city-select`, `insights-top-words`, `insights-key-phrases`, `insights-brands`, `insights-landmarks`, `insights-aspects`, `eval-bleu-chart`, `eval-confusion`, `eval-ablation`, `resources-list`, `resource-link`.

---

## 3. File ownership (one writer per file per wave)

| Path | W0 | W1 | W2 | W3 |
|---|---|---|---|---|
| `.gitignore`, `requirements.txt`, `scripts/common.py`, `scripts/__init__.py`, `scripts/{nlp,mt,data,eval}/__init__.py`, `.venv/` | BUILD | – | BUILD | BUILD |
| `netlify.toml`, `scripts/netlify_build.sh`, `netlify/plugins/build-cache/**` | BUILD | BUILD | BUILD | BUILD |
| `web/package.json`, `web/package-lock.json` | BUILD | – (frozen) | BUILD | BUILD |
| `web/vite.config.js` | BUILD | MT | BUILD | BUILD |
| `README.md` | – | – | – | BUILD (W3b) |
| `scripts/data/sample_reviews.py`, `scripts/data/fetch_tatoeba.py`, `scripts/data/phrases_seed.json`, `scripts/data/DATASETS.md`, `tests/test_sample_reviews.py`, `tests/test_fetch_tatoeba.py` | – | DATA | DATA (fixes) | DATA (fixes) |
| `scripts/build_nlp.py`, `tests/test_build_nlp.py` | – | – | DATA | DATA (fixes) |
| `scripts/nlp/nltk_part.py`, `web/src/py/nlp_runtime.py`, `tests/test_nltk_part.py`, `tests/test_nlp_runtime.py` | – | NLTK | NLTK (fixes) | NLTK (fixes) |
| `scripts/nlp/spacy_part.py`, `scripts/nlp/entity_patterns.json`, `scripts/build_lemmas.py`, `tests/test_spacy_part.py`, `tests/test_build_lemmas.py` | – | SPACY | SPACY (fixes) | SPACY (fixes) |
| `scripts/mt/marian.py`, `scripts/mt/masking.py`, `scripts/mt/masking_cases.json`, `scripts/translate_phrasebook.py`, `scripts/fetch_models.py`, `web/src/translator.js`, `web/src/mt-worker.js`, `web/src/entities.js`, `web/scripts/copy-ort.mjs`, `web/scripts/test-entities.mjs`, `tests/test_masking.py`, `tests/test_marian.py`, `tests/test_translate_phrasebook.py` | – | MT | MT (fixes) | MT (fixes) |
| `scripts/fetch_nltk_data.py`, `scripts/fetch_pyodide.py`, `web/src/nlp-worker.js`, `web/src/nlp-client.js`, `web/scripts/smoke-pyodide.mjs`, `tests/test_fetch_nltk_data.py` | – | PYO | PYO (fixes) | PYO (fixes) |
| `web/index.html`, `web/src/main.js`, `web/src/router.js`, `web/src/pages/**`, `web/src/components/**`, `web/src/charts.js`, `web/src/data.js`, `web/src/resources.js`, `web/src/styles.css`, `web/public/favicon.svg`, `web/scripts/copy-fixtures.mjs` | – | FE | FE (fixes) | FE (fixes) |
| `pytest.ini`, `tests/conftest.py`, `tests/test_contracts.py`, `tests/test_static_compliance.py`, `tests/e2e/**` | – | QA | QA (fixes) | QA |
| `scripts/evaluate.py`, `scripts/eval/traveler_pairs.json`, `web/src/content/evaluation.js`, `tests/test_evaluate.py` | – | EVAL | EVAL (fixes) | EVAL |
| `schemas/**`, `docs/08-build-plan.md` | ORC | ORC | ORC | ORC |
| `knowledge/meta-agent/audit-log.md` | – | – | – | META (W4) |
| Generated, git-ignored: `.cache/`, `build/`, `web/public/{data,models,pyodide,nltk_data,ort}/`, `web/dist/`, `node_modules/` | written only by the scripts above | | | |

Producer → consumer chain at build time:

```
fetch_nltk_data (PYO) ─┐
sample_reviews (DATA) ─┼─> build_nlp (DATA: nltk_part + spacy_part) ─> gazetteer.json, insights.json, svg/*.svg, build/phrasebook_base.json
fetch_tatoeba (DATA) ──┘                                     │
                                  translate_phrasebook (MT) <┘ ─> phrasebook.json ─> build_lemmas (SPACY) ─> lemmas_{en,es,it,fr}.json
                                  evaluate (EVAL: sample, gazetteer, traveler_pairs, tatoeba, marian, masking) ─> eval.json
fetch_models (MT) ─> web/public/models/   fetch_pyodide (PYO) ─> web/public/pyodide/   (independent; may run in background)
pytest tests/test_contracts.py (gate) ─> npm ci ─> prebuild copy-ort (MT) ─> vite build ─> web/dist
```

---

## 4. Waves

| Wave | Runs in parallel | Waits on | Done when |
|---|---|---|---|
| **W0** env + skeleton | `netlify-build-engineer` (W0) | contracts (done) | `.venv` works, `web/node_modules` installed, skeleton committed |
| **W1** build all parts | `data-engineer`, `nltk-expert`, `spacy-expert`, `mt-engineer`, `pyodide-engineer`, `frontend-engineer`, `qa-engineer`, `evaluation-analyst`, `netlify-build-engineer` (W1) — **9 in parallel** | W0 | each prompt's done-test passes; main session commits per owner |
| **W2a** compose + review | `data-engineer` (W2 composer), `netlify-build-engineer` (W2 wiring), and **8 peer reviews in parallel**: R1–R8 | W1 | composer outputs validate; every review returned findings |
| **W2b** fixes | each owner with findings, in parallel (prompt template §5.3) | W2a | findings closed or explicitly deferred |
| **W3a** full local build | `netlify-build-engineer` (W3a) | W2b | `bash scripts/netlify_build.sh` exits 0 from a clean `web/public` |
| **W3b** verify + docs | `qa-engineer` (W3b), `evaluation-analyst` (W3b), `frontend-engineer` (W3b), `netlify-build-engineer` (W3b README) — parallel | W3a | pytest + Playwright + network audit green; README written |
| **W3c** fixes | owners of failing items, parallel; then QA re-run | W3b | all green |
| **W4** sign-off + push | `meta-agent` (W4 audit) ∥ orchestrator DoD check; then main session merges to `main` and pushes | W3c | §0 DoD all ticked |

Peer reviews in W2a (read-only; reviewers do **not** edit, they return findings):

| Review | Reviewer | Reviews (owner) | Focus |
|---|---|---|---|
| R1 | `nltk-expert` | DATA W1 (sampling, tatoeba, seeds) | cleaning, determinism, tokenization-friendly text, seed phrases vs. corpus |
| R2 | `evaluation-analyst` | NLTK W1 (`nltk_part.py`) | collocation measures, VADER thresholds, BLEU/chrF correctness |
| R3 | `pyodide-engineer` | NLTK W1 (`nlp_runtime.py`) + MT W1 browser code (`mt-worker.js`, `translator.js`, `copy-ort.mjs`) | runs in Pyodide; worker messaging; self-hosting, no CDN defaults |
| R4 | `mt-engineer` | SPACY W1 (patterns, gazetteer, lemmas) + EVAL W1 `traveler_pairs.json` | mask flags, ES/IT/FR variants, reference translation quality |
| R5 | `spacy-expert` | MT W1 masking (`masking.py` ↔ `entities.js` parity) + DATA W2 composer use of `spacy_part` | entity matching, word boundaries, Unicode |
| R6 | `nltk-expert` | PYO W1 (`fetch_nltk_data.py`, `nlp-worker.js`, `fetch_pyodide.py`) | nltk_data layout, minimal wheel set |
| R7 | `qa-engineer` | FE W1 (all pages, Resources, a11y, test ids) | test ids, a11y, no external requests, Resources links |
| R8 | `meta-agent` | BUILD W0/W1 + whole tree for doc-07 compliance | `knowledge/orchestrator/03-compliance-checklist.md` |

---

## 5. Prompts

### PROMPT: netlify-build-engineer (W0)

You are `netlify-build-engineer` (Bruno). Task **W0 — environment and repo skeleton** for the Traveler Translator. Repo: `/home/user/NLPFinal2026`. Read §1–§4 of `docs/08-build-plan.md` first (Step 0 rules in §2 apply). You are the only agent running; nine experts start in parallel right after you, all depending on your environment, so be fast and exact.

**Goal:** a working Python 3.12 venv with all build dependencies, an installed Vite web package, the shared helper `scripts/common.py`, the package skeleton, `.gitignore`, and first versions of `netlify.toml` and `scripts/netlify_build.sh`.

**Outputs (you own these files):**
1. `.gitignore`: `.venv/`, `.cache/`, `build/`, `__pycache__/`, `.pytest_cache/`, `web/node_modules/`, `web/dist/`, `web/public/data/`, `web/public/models/`, `web/public/pyodide/`, `web/public/nltk_data/`, `web/public/ort/`, `tests/e2e/node_modules/`, `tests/e2e/test-results/`, `tests/e2e/playwright-report/`, `.netlify/`, `.env`, `*.log`.
2. `requirements.txt`, pinned with `==` (latest versions that support Python 3.12 today; check PyPI): `nltk`, `spacy` (3.8.x, matching models 3.8.0), the four model wheels by URL from GitHub releases (`en_core_web_sm`, `es_core_news_sm`, `it_core_news_sm`, `fr_core_news_sm`, all 3.8.0: `https://github.com/explosion/spacy-models/releases/download/<name>-3.8.0/<name>-3.8.0-py3-none-any.whl`), `pandas`, `pyarrow`, `huggingface_hub`, `transformers` (one that supports `MarianMTModel`/`MarianTokenizer`), `sentencepiece`, `sacremoses`, `torch` **CPU wheel** (`--extra-index-url https://download.pytorch.org/whl/cpu` at the top and a `+cpu` local-version pin so pip cannot pick the CUDA build from PyPI), `scikit-learn`, `jsonschema`, `pytest`. Document each pin's reason in a comment line only where non-obvious.
3. Package skeleton: empty `scripts/__init__.py`, `scripts/nlp/__init__.py`, `scripts/mt/__init__.py`, `scripts/data/__init__.py`, `scripts/eval/__init__.py`.
4. `scripts/common.py` implementing **exactly** the interface in §2.1 of the plan (`ROOT`, `CACHE_DIR`, `BUILD_DIR`, `DATA_OUT`, `SCHEMAS_DIR`, `CONTRACT_VERSION="1.0.0"`, `CITIES`, `LANGS`, `DIRECTIONS`, `now_iso`, `env_int`, `read_json`, `write_json(path,obj,schema=None)` with Draft 2020-12 validation + `FormatChecker`, `validate`, `git_commit`, `Timer`). On import it sets defaults (only if unset) `HF_HOME=<ROOT>/.cache/huggingface` and `NLTK_DATA=<ROOT>/.cache/nltk_data` in `os.environ`, and prepends that NLTK path to `nltk.data.path` lazily (don't import nltk at module import).
5. `.venv`: `/usr/bin/python3.12 -m venv /home/user/NLPFinal2026/.venv` and `.venv/bin/pip install -r requirements.txt` (use `PIP_CACHE_DIR=/home/user/NLPFinal2026/.cache/pip`). Then seed the NLTK data cache for the W1 experts: `.venv/bin/python -m nltk.downloader -d .cache/nltk_data punkt_tab stopwords vader_lexicon` (PYO formalizes this in W1 with the same directory).
6. `web/package.json` (`"type": "module"`, `"private": true`, name `traveler-translator`), exact pins (no `^`): `dependencies: {"@huggingface/transformers": "<latest 3.x or newer stable>"}`, `devDependencies: {"vite": "<latest stable>"}`; scripts: `"dev": "vite"`, `"fixtures": "node scripts/copy-fixtures.mjs"`, `"prebuild": "node scripts/copy-ort.mjs"`, `"build": "vite build"`, `"preview": "vite preview --port 4173 --strictPort"`. (`copy-ort.mjs` and `copy-fixtures.mjs` are written in W1 by MT and FE; until then `npx vite build` is used directly.) Run `npm --prefix web install` to produce `web/package-lock.json`.
7. `web/vite.config.js`: `root` = web dir, `publicDir: "public"`, `build: { outDir: "dist", target: "es2022", emptyOutDir: true }`, `worker: { format: "es" }`, `optimizeDeps: { exclude: ["@huggingface/transformers"] }`, `server/preview` on `127.0.0.1`. (MT may edit this file in W1.)
8. `netlify.toml` v0: `[build] command = "bash scripts/netlify_build.sh"`, `publish = "web/dist"`, `[build.environment] PYTHON_VERSION = "3.12"`, `NODE_VERSION = "22"`; headers: `/models/*`, `/pyodide/*`, `/ort/*`, `/nltk_data/*` → `Cache-Control: public, max-age=31536000, immutable`; `/*.wasm` and `/pyodide/*.wasm`, `/ort/*.wasm` → `Content-Type: application/wasm`; `/data/*` → `Cache-Control: public, max-age=300`. No `[functions]`, no redirects to other hosts.
9. `scripts/netlify_build.sh` v0 (`set -euo pipefail`): detect Netlify (`$NETLIFY == "true"`) → use `python` on PATH (Netlify auto-installs `requirements.txt`; still run `pip install -r requirements.txt` if imports fail); else use/create `.venv`. Export the env vars from §2 rule 6. Then run the pipeline in this order, each wrapped in a timing function, failing with a clear message if a module file does not exist yet: `scripts.fetch_nltk_data` → `scripts.data.sample_reviews` → `scripts.data.fetch_tatoeba` → `scripts.build_nlp` → `scripts.translate_phrasebook` → `scripts.build_lemmas` → `scripts.evaluate` → `scripts.fetch_models` → `scripts.fetch_pyodide` → `python -m pytest tests/test_contracts.py -q` → `npm --prefix web ci` → `npm --prefix web run build`. Print a timing table at the end. Support `--skip-python` (only web build) and `--only <step>` for debugging.

**Done-test (all must pass, paste the output summary in the handoff):**
- `.venv/bin/python -c "import nltk, spacy, pandas, pyarrow, transformers, torch, sklearn, jsonschema, huggingface_hub; [spacy.load(m) for m in ['en_core_web_sm','es_core_news_sm','it_core_news_sm','fr_core_news_sm']]; print(torch.__version__, torch.cuda.is_available())"` → prints a `+cpu` version and `False`.
- `.venv/bin/python -c "from scripts.common import write_json, read_json, DATA_OUT; import json; write_json('/tmp/x.json', read_json('schemas/examples/eval.example.json'), schema='eval'); print('ok')"` → `ok`; and a deliberately invalid object raises `ValidationError`.
- `ls .cache/nltk_data/{tokenizers/punkt_tab,corpora/stopwords,sentiment}` succeeds.
- `npm --prefix web ls vite @huggingface/transformers` shows the pinned versions.
- `bash -n scripts/netlify_build.sh` passes.

**Constraints:** cite Netlify docs for every `netlify.toml` key (https://docs.netlify.com/build/configure-builds/file-based-configuration/, https://docs.netlify.com/build/configure-builds/manage-dependencies/), PyTorch CPU install docs (https://pytorch.org/get-started/locally/), spaCy model install docs (https://spacy.io/usage/models#download-pip). No secrets anywhere. No git writes. End with the §2 handoff note (next owner: all W1 experts).

---

### PROMPT: data-engineer (W1)

You are `data-engineer` (Dana). Task **W1-DATA — review sample, Tatoeba pairs, phrase seeds, dataset card**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply) and `schemas/sample.schema.json`. Other experts are working in parallel on other files; touch only yours.

**Outputs (you own):**
1. `scripts/data/sample_reviews.py` → `build/sample.json` validating against `schemas/sample.schema.json` (use `scripts.common.write_json(..., schema="sample")`).
   - Download with `huggingface_hub.hf_hub_download(repo_id="Dricz/515k-Hotel-Reviews-In-Europe", repo_type="dataset", revision="refs/convert/parquet", filename=<parquet path>)` into `HF_HOME` (`.cache/huggingface`). Verified facts: main sha `cdaea79962c5d667dd5177956ef0353001f6ade3`; the parquet conversion lives under `default/train/` — **verify the exact filename** (`0000.parquet` vs `0.parquet`) with `HfApi().list_repo_files(..., revision="refs/convert/parquet")`, then pin the resolved revision sha in a constant and record it in `source.revision`. Fallback: `Hotel_Reviews.csv` at the main sha (238 MB) if parquet fails.
   - Read only needed columns (`pd.read_parquet(path, columns=[...])`): `Hotel_Address`, `Hotel_Name`, `Review_Date`, `Positive_Review`, `Negative_Review`, `Reviewer_Score`.
   - City from the address tail (`… Barcelona Spain`, `… Milan Italy`, `… Paris France`). Keep only Barcelona, Milan, Paris.
   - Clean: strip whitespace; map placeholders (`No Negative`, `No Positive`, `Nothing`, `nothing`, `N A`, `NA`, `none` — case-insensitive, whole field) to `""`; collapse spaces; NFC-normalize; parse date to `YYYY-MM-DD`; drop rows where both texts are empty.
   - Sample `SAMPLE_PER_CITY` (default 3000, `--per-city`) per city with `random_state=SEED` (default 2026, `--seed`), sorted deterministically; ids `BCN-00001`/`MIL-…`/`PAR-…`; `score_label` with bands neg < 6.0, pos ≥ 8.5 (stored in `params.score_bands`).
   - Skip if `build/sample.json` exists with the same params + revision (unless `--force`). Print timing.
2. `scripts/data/fetch_tatoeba.py` → `build/tatoeba_pairs.json` = `{"version","generated_at","skipped": bool,"reason": str|null,"source": {...},"pairs": {"es": [{"id","en","tgt"}], "it": [...], "fr": [...]}}`. Only when `HF_TOKEN` is set (never print it): download `Helsinki-NLP/tatoeba_mt` test splits for eng-spa / eng-ita / eng-fra (verify the config names and that it is gated; cite the dataset card), filter 3–25 words, dedupe, sample `EVAL_MAX_PAIRS` (default 200) per language with `SEED`. Without a token, write `skipped: true, reason: "HF_TOKEN not set"` and exit 0. Directions X→EN reuse the same pairs reversed.
3. `scripts/data/phrases_seed.json` = `{"version":"1.0.0","phrases":[{"category","en","keywords":[...]}]}` with **70–90** natural, polite traveler phrases in English across categories `basics, hotel, food, transport, directions, problems` (≥ 8 each). `keywords` are 1–3 lowercase bigrams/trigrams that would appear in hotel reviews (e.g. "Is breakfast included?" → `["breakfast included"]`, "The air conditioning does not work." → `["air conditioning"]`, "Where is the nearest metro station?" → `["metro station"]`). No entity names here (NER-templated phrases are added by the composer in W2).
4. `scripts/data/DATASETS.md`: dataset card for the 515K reviews (HF + Kaggle origin, license as stated on the cards, columns used, cleaning, sampling, revision), Tatoeba (CC BY 2.0 FR, gated, contamination caveat), and our hand-written pairs. Links: https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe, https://www.kaggle.com/datasets/jiashenliu/515k-hotel-reviews-data-in-europe, https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt, https://tatoeba.org/en/downloads.
5. Tests: `tests/test_sample_reviews.py` (city extraction, placeholder cleaning, score bands, determinism with the same seed, output validates — use a tiny in-memory DataFrame; refactor the script so the pure functions are importable), `tests/test_fetch_tatoeba.py` (no-token path writes `skipped: true`, monkeypatch env).

**Done-test:**
- `.venv/bin/python -m scripts.data.sample_reviews` → `build/sample.json` with 3 × 3000 reviews, validates, second run skips in < 2 s.
- `env -u HF_TOKEN .venv/bin/python -m scripts.data.fetch_tatoeba` → skipped file, exit 0.
- `.venv/bin/python -m pytest tests/test_sample_reviews.py tests/test_fetch_tatoeba.py -q` → all pass.
- Report in the handoff: parquet filename + resolved sha, rows per city before sampling, share of empty pos/neg fields, score_label distribution per city, runtime.

**Constraints:** downloads only in these build scripts, cached in `.cache/`. Raw review text exists only in `build/sample.json` (git-ignored) — never under `web/`. Cite pandas `read_parquet` (https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html) and `hf_hub_download` (https://huggingface.co/docs/huggingface_hub/guides/download). No git writes; no pip installs. End with the §2 handoff note (next owner: data-engineer W2 composer, evaluation-analyst).

---

### PROMPT: nltk-expert (W1)

You are `nltk-expert` (Nora). Task **W1-NLTK — the NLTK part: build-time corpus statistics and the browser (Pyodide) runtime**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply), `schemas/insights.schema.json` (the `nltk` and `vader` blocks) and `schemas/sample.schema.json` (your input records). Other experts work in parallel; touch only your files.

**Outputs (you own):**
1. `scripts/nlp/nltk_part.py` implementing **exactly** the `nltk_part` interface in §2.1:
   - Tokenizing: `sent_tokenize`/`word_tokenize` with `language=LANG_NAMES[lang]` (punkt_tab). Document how you handle Romance elisions/apostrophes (e.g. `l'hôtel`, `dov'è`) — e.g. a regex/`ToktokTokenizer` choice for es/it/fr — with a doc link.
   - Stopwords: `stopwords.words(<language>)` + a small documented domain stoplist (e.g. "would", "could", "also", "us", "get", "one") — keep "staff", "room", "breakfast" (they are the point).
   - Top words: `FreqDist` over normalized tokens per city (`top_words`, top_n=30).
   - Top bigrams/trigrams: frequency of n-grams over normalized tokens **within sentences** (don't join across sentence/field boundaries).
   - Key phrases: `BigramCollocationFinder`/`TrigramCollocationFinder` with `apply_freq_filter(min_freq)`, ranked by `likelihood_ratio` (bigrams) and `pmi` (trigrams, freq ≥ 3); fill `key_phrase` items (`term`, `count`, `score` 1 dp, `measure`, `n`).
   - VADER: `SentimentIntensityAnalyzer` (one cached instance), thresholds `VADER_POS=0.05`, `VADER_NEG=-0.05`. `city_vader_block`: sentence-level VADER over both fields (`n_sentences`, `mean_compound`, `label_counts`), `mean_compound_positive_field`, `mean_compound_negative_field`, and Pearson r between review-level compound (on `positive_text + " " + negative_text`) and `reviewer_score` (plain Python or `statistics.correlation`; `null` if undefined).
   - Praise vs complaint phrases: bigrams/trigrams mined from sentences with compound ≥ 0.05 (`pos_phrases`) and ≤ -0.05 (`neg_phrases`), each with `count` and `mean_compound`.
   - `mine_collocations(reviews)` across all cities (for confirming phrasebook seeds in W2).
   - `corpus_bleu_score` (NLTK `corpus_bleu`, tokens from `word_tokenize` in the right language, lowercase; return 0–100, 1 dp; document smoothing choice) and `corpus_chrf_score` (`nltk.translate.chrf_score.corpus_chrf`, 0–100).
   - Performance: the composer will call you on 3 × 3000 reviews; keep each city under ~20 s on 4 CPUs (cache VADER per sentence within a call).
2. `web/src/py/nlp_runtime.py` — the Python that runs **inside Pyodide** in the browser (PYO loads it as a string into the worker). Functions: `setup(nltk_data_dir="/nltk_data")` (append to `nltk.data.path`; build the VADER analyzer once; **no downloads**), `analyze(text: str, lang: str) -> dict` returning `{"lang", "sentences": [{"text", "tokens": [{"text", "is_stop", "is_alpha"}]}], "vader": {...} | None}` (VADER only when `lang == "en"`), and `vader(text) -> dict`. Inputs ≤ 2,000 chars (truncate). Only use NLTK + stdlib (it must run on Pyodide's NLTK; the data available in the browser is exactly `tokenizers/punkt_tab/{english,spanish,italian,french}`, `corpora/stopwords/{english,spanish,italian,french}`, `sentiment/vader_lexicon.zip`).
3. Tests: `tests/test_nltk_part.py` (shapes match the insights schema blocks — validate a composed fake city object against `schemas/insights.schema.json` using `schemas/examples/sample.example.json` as input; VADER sign on obvious sentences; BLEU = 100 for identical hyps/refs; collocations deterministic) and `tests/test_nlp_runtime.py` (import `web/src/py/nlp_runtime.py` with `importlib.util.spec_from_file_location`, call `setup(os.environ["NLTK_DATA"])`, check `analyze("Where is the train station? I love it.", "en")` and a Spanish/Italian/French sentence).

**Done-test:**
- `.venv/bin/python -m pytest tests/test_nltk_part.py tests/test_nlp_runtime.py -q` → pass.
- If `build/sample.json` exists (DATA may finish before you), also time `city_nltk_block` + `city_vader_block` on one real city and report the numbers; otherwise run on the example sample.
- Paste in the handoff a short sample of the output for one city (top 5 words, top 5 key phrases, VADER block).

**Constraints:** no `nltk.download()` anywhere in your code (data is provided at `NLTK_DATA` by `scripts/fetch_nltk_data.py`, PYO; in this container it is already seeded in `.cache/nltk_data`). No file writes from `nltk_part.py`. Cite NLTK docs: https://www.nltk.org/api/nltk.tokenize.html, https://www.nltk.org/howto/collocations.html, https://www.nltk.org/api/nltk.sentiment.vader.html, https://www.nltk.org/api/nltk.translate.bleu_score.html, https://www.nltk.org/api/nltk.translate.chrf_score.html. No git writes; no pip installs. End with the §2 handoff note (next owners: data-engineer W2 composer, pyodide-engineer, evaluation-analyst).

---

### PROMPT: spacy-expert (W1)

You are `spacy-expert` (Sol). Task **W1-SPACY — the spaCy part: NER + EntityRuler (hotel brands, landmarks, transport), noun-chunk aspects with sentiment, lemma lexicons, parse SVGs**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; **D1 domain mapping** is binding), and the schemas `gazetteer`, `insights` (`spacy` block), `lemmas`, `phrasebook`, `sample`. Other experts work in parallel; touch only your files.

**Outputs (you own):**
1. `scripts/nlp/entity_patterns.json` = `{"version":"1.0.0","patterns":[{"label","pattern","city","mask","canonical"?,"lang"?}]}` for spaCy's EntityRuler (`pattern` is a string phrase or a token-pattern list):
   - `BRAND` (≥ 25 hotel chains/brands seen in European reviews: Hilton, Marriott, Sheraton, Westin, Holiday Inn, Crowne Plaza, InterContinental, NH, NH Collection, Novotel, Ibis, Mercure, Pullman, Sofitel, Radisson, Meliá, Barceló, H10, Catalonia, Best Western, Hyatt, Kempinski, Four Seasons, Mandarin Oriental, Starhotels, UNA, AC Hotels …; `city: null`).
   - `LANDMARK` (≥ 15 per city: Barcelona — Sagrada Familia, La Rambla/Las Ramblas, Park Güell, Casa Batlló, Plaça Catalunya, Barceloneta, Camp Nou, Gothic Quarter/Barri Gòtic, La Boqueria …; Milan — Duomo, Galleria Vittorio Emanuele II, La Scala, Sforza Castle/Castello Sforzesco, Navigli, Brera, San Siro …; Paris — Eiffel Tower/Tour Eiffel, Louvre, Notre-Dame, Arc de Triomphe, Champs-Élysées, Montmartre, Sacré-Cœur, Musée d'Orsay, Le Marais …) with ES/IT/FR/local variants as separate patterns sharing a `canonical`.
   - `TRANSPORT` (stations, airports, named lines per city: Barcelona Sants, El Prat, Milano Centrale, Malpensa, Linate, Gare du Nord, Gare de Lyon, Charles de Gaulle, Orly, RER, …). Generic words that would mangle translation (e.g. bare "Metro") get `mask: false` (highlight only).
2. `scripts/nlp/spacy_part.py` implementing **exactly** the `spacy_part` interface in §2.1:
   - `load()`: `spacy.load(MODELS[lang])`; add `nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER"})` and the patterns (labels are custom; `ent.ent_id_`/`id` can carry `canonical`). Disable components you don't need per task for speed.
   - `analyze_corpus()`: iterate both fields of each review with `nlp.pipe(..., batch_size, n_process)` and `as_tuples=True` (context = city + field). Per city return the insights `spacy` block: `entities` (statistical NER GPE/LOC/FAC/ORG/PERSON/NORP, top 30, normalized text), `brands`, `landmarks`, `transport` (ruler hits, counted by `canonical` when present), `aspects` (noun chunks → strip determiners/pronouns/punctuation, lemmatize, lowercase, drop generic chunks like "it", "everything", "nothing", "hotel", min count 5; per aspect `count`, `mean_compound` = mean of `sentiment_fn(sentence_text)` over mentioning sentences, `pos_share`/`neg_share` with thresholds 0.05/-0.05, `negative_field_share`), `aspect_pairs` (`amod` adjective → noun head, and `acomp`/copula "room was dirty" → (dirty, room); lemmas; min count 3; `mean_compound`). Cache `sentiment_fn` per sentence. Also return `entity_counts` for the gazetteer.
   - `build_gazetteer_entries()`: union of ruler patterns (all, `source:"ruler"`, count from hits), statistical NER GPE/LOC/FAC/ORG with count ≥ `min_ner_count` (`source:"ner"`, drop strings that are lowercase common nouns, numbers, < 2 chars, > 80 chars), and hotel names from `reviews[].hotel_name` (`label:"HOTEL"`, `source:"dataset"`, count = reviews). Dedupe case-insensitively (prefer ruler > dataset > ner), sort by length desc then count desc. Every entry valid per `schemas/gazetteer.schema.json` item.
   - `phrase_info()`, `dep_svg()` (displaCy `style="dep"`, `jupyter=False`, compact; the SVG must be a standalone file starting with `<svg`, readable in an `<img>` tag), `lexicon()`.
   - Speed target: 3 × 3000 reviews (≈ 18k fields) in < 3 min on 4 CPUs (`n_process=2` if it helps; measure).
3. `scripts/build_lemmas.py` → `web/public/data/lemmas_{en,es,it,fr}.json` (schema `lemmas`): EN from `phrasebook.json` `en` texts + the top 3000 corpus vocabulary (`build/sample.json`, via `nlp.pipe` over a seeded subset, or `insights.json` top words if you prefer — document it) + `scripts/eval/traveler_pairs.json` EN side if present; ES/IT/FR from `phrasebook.json` `translations` + `traveler_pairs.json` (if present) + `build/tatoeba_pairs.json` targets (if not skipped). Use the matching `*_core_news_sm` model per language. `stats.sources` counts per source. Each file < 1 MB.
4. Tests: `tests/test_spacy_part.py` (ruler finds "Sagrada Familia", "NH", "Gare de Lyon" in sentences; aspects/pairs on tiny inline texts like "The breakfast buffet was great but the air conditioning was noisy." with a stub `sentiment_fn`; gazetteer entries validate; `dep_svg` returns `<svg…`) and `tests/test_build_lemmas.py` (run on `schemas/examples/phrasebook.example.json` copied into a tmp dir; outputs validate against `schemas/lemmas.schema.json`).

**Done-test:**
- `.venv/bin/python -m pytest tests/test_spacy_part.py tests/test_build_lemmas.py -q` → pass.
- If `build/sample.json` exists, run `analyze_corpus` on one real city and report timing, top 5 brands/landmarks/aspects/aspect pairs, and the gazetteer size by label.

**Constraints:** spaCy runs **only at build time** (not in the browser). No downloads at runtime; models come from `requirements.txt` (already installed in `.venv`). Cite: https://spacy.io/api/entityruler, https://spacy.io/usage/rule-based-matching#entityruler, https://spacy.io/usage/linguistic-features#noun-chunks, https://spacy.io/usage/linguistic-features#dependency-parse, https://spacy.io/usage/visualizers, https://spacy.io/api/language#pipe, https://spacy.io/models. No git writes; no pip installs. End with the §2 handoff note (next owners: data-engineer W2 composer, mt-engineer, evaluation-analyst).

---

### PROMPT: mt-engineer (W1)

You are `mt-engineer` (Marco). Task **W1-MT — translation: build-time MarianMT + masking, phrasebook translation, model fetch, and the browser translator**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; D7 and D9 are binding), `schemas/phrasebook.schema.json`, `schemas/gazetteer.schema.json`. Other experts work in parallel; touch only your files.

**Outputs (you own):**
1. `scripts/mt/marian.py` (interface §2.1): `MarianMTModel`/`MarianTokenizer` for `Helsinki-NLP/opus-mt-{en-es,es-en,en-it,it-en,en-fr,fr-en}`, CPU, `torch.inference_mode()`, deterministic generation (document `num_beams` choice and note any mismatch with what Transformers.js does in the browser), download with `snapshot_download(..., revision=<pinned sha>, allow_patterns=[config.json, generation_config.json, tokenizer_config.json, vocab.json, source.spm, target.spm, *.safetensors or pytorch_model.bin — only one weight format])` into `HF_HOME`. Resolve and **pin** the current commit sha of all 12 repos (6 Helsinki + 6 Xenova) with `HfApi().model_info(...).sha`; confirm all 6 Xenova repos exist and contain `onnx/encoder_model_quantized.onnx` and `onnx/decoder_model_merged_quantized.onnx` (verified for en-es: sha `4b002a4c7edd54a7ced58877258b87f7efd3f892`, ≈ 52 + 60 MB). Disk cache of translations in `.cache/mt/translations.json` keyed by `sha1(direction|revision|text)`.
2. `scripts/mt/masking.py` + `scripts/mt/masking_cases.json` (≥ 15 cases: multi-word, accents `Plaça`/`Güell`/`Champs-Élysées`, overlapping candidates → longest wins, word boundaries "NH" not inside "NHS", case-insensitive, `mask:false` entries ignored, placeholders returned with extra spaces/case changes `xent 0 x`, missing/duplicated placeholders → `ok=false`). Placeholder format `XENT{n}X` (n from 0, left to right).
3. `web/src/entities.js`: same algorithm as `masking.py` (NFC-normalize, Unicode-aware boundaries with `\p{L}` + `u` flag); plus `web/scripts/test-entities.mjs` that runs every case in `scripts/mt/masking_cases.json` with plain `node` and exits non-zero on failure.
4. `scripts/translate_phrasebook.py`: read `build/phrasebook_base.json` (same shape as `phrasebook.json` entries but **without** `translations`; top-level `{"version","generated_at","categories","entries"}`), translate every `en` into es/it/fr with `marian.translate` using `translate_with_masking` and the entries of `web/public/data/gazetteer.json` (if absent, no masking), write `web/public/data/phrasebook.json` with `models` = `{"en-es": model_label("en-es"), ...}` via `write_json(..., schema="phrasebook")`. Skip if inputs + model revisions unchanged.
5. `scripts/fetch_models.py`: download the 6 `Xenova/opus-mt-*` repos at the pinned revisions with `allow_patterns` = `config.json`, `generation_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `vocab.json` (only if needed), `onnx/encoder_model_quantized.onnx`, `onnx/decoder_model_merged_quantized.onnx` into `HF_HOME`, then copy into `web/public/models/Xenova/opus-mt-<dir>/` preserving the `onnx/` layout. Skip files already present with matching size. Print total MB. Log each file > 50 MB (BUILD needs this for the Netlify size check).
6. `web/scripts/copy-ort.mjs` (runs as npm `prebuild`): copy the ONNX Runtime Web `.wasm` (and the matching `.mjs` loader files if the installed version needs them) that `@huggingface/transformers` actually uses from `web/node_modules/onnxruntime-web/dist/` (or wherever the installed version resolves) to `web/public/ort/`. Fail loudly if none found.
7. `web/src/mt-worker.js` (module worker) + `web/src/translator.js` (interface §2.1). In the worker: `import { pipeline, env } from "@huggingface/transformers"`; `env.allowRemoteModels = false; env.allowLocalModels = true; env.localModelPath = "/models/"; env.backends.onnx.wasm.wasmPaths = "/ort/"`; set `numThreads` sensibly (no COOP/COEP headers are planned → assume single-thread unless you ask BUILD for headers); `pipeline("translation", "Xenova/opus-mt-<dir>", { dtype: "q8", device: "wasm", progress_callback })`; lazy-load per direction, keep at most 2 pipelines in memory. `translateSentences` masks with `entities.js` (when `mask` and a gazetteer are given), translates sentence by sentence, unmasks, falls back to unmasked translation when `unmask` reports `ok=false`, and returns `entities` spans for highlighting.
8. You may edit `web/vite.config.js` in W1 if Transformers.js/ORT needs it (document why). Do not edit `web/package.json`.
9. Tests: `tests/test_masking.py` (all `masking_cases.json`), `tests/test_translate_phrasebook.py` (monkeypatched `translate`; output validates against the phrasebook schema using `schemas/examples/phrasebook.example.json` minus translations as input), `tests/test_marian.py` (`@pytest.mark.slow`: en-es "Where is the train station?" → contains "estación").

**Done-test:**
- `.venv/bin/python -m pytest tests/test_masking.py tests/test_translate_phrasebook.py -q` and `node web/scripts/test-entities.mjs` → pass (same cases, same results).
- `.venv/bin/python -m pytest tests/test_marian.py -q -m slow` → pass.
- `.venv/bin/python -m scripts.fetch_models` → 6 model dirs, ≈ 680 MB total, rerun skips in < 5 s.
- Placeholder-survival spike: 20 entity-bearing sentences per EN→X direction through `translate_with_masking`; report survival % and fallback % per direction in the handoff (doc 07 risk table; pass ≥ 95 %).
- `npm --prefix web run prebuild` populates `web/public/ort/` with the wasm files; report their names/sizes.
- In-browser E2E is QA's job (W3b); you confirm `grep -RnE "jsdelivr|unpkg" web/src` is empty and `npx vite build` (run inside `web/`) succeeds with your modules present.

**Constraints:** runtime fetches only `/models/` and `/ort/`. Never set `allowRemoteModels = true`. Cite: https://huggingface.co/docs/transformers.js/api/env, https://huggingface.co/docs/transformers.js/custom_usage, https://huggingface.co/docs/transformers.js/guides/dtypes, https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html, https://huggingface.co/docs/transformers/model_doc/marian, https://huggingface.co/docs/huggingface_hub/guides/download. No git writes; no pip/npm installs. End with the §2 handoff note (next owners: frontend-engineer, evaluation-analyst, netlify-build-engineer — include the model size table).

---

### PROMPT: pyodide-engineer (W1)

You are `pyodide-engineer` (Wren). Task **W1-PYO — self-hosted Pyodide + NLTK in a Web Worker, nltk_data packaging**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; D9 binding). Other experts work in parallel; touch only your files. The Python code that runs inside Pyodide (`web/src/py/nlp_runtime.py`) is written in parallel by `nltk-expert` with the interface in §2.1 — load it, don't write it.

**Outputs (you own):**
1. `scripts/fetch_nltk_data.py`: `nltk.download(<pkg>, download_dir=.cache/nltk_data)` for `punkt_tab`, `stopwords`, `vader_lexicon` (skip if present), then build **`web/public/nltk_data/nltk_data.zip`** containing only `tokenizers/punkt_tab/{english,spanish,italian,french}/…`, `corpora/stopwords/{english,spanish,italian,french}`, `sentiment/vader_lexicon.zip` (stored paths relative to the nltk_data root), plus `web/public/nltk_data/manifest.json` (`{"version","generated_at","files":[...],"bytes":n}`). Deterministic zip (fixed timestamps) so the cache headers stay valid.
2. `scripts/fetch_pyodide.py`: `PYODIDE_VERSION = "314.0.8"` (verify it is the current stable on https://github.com/pyodide/pyodide/releases and that `loadPackage("nltk")` is supported in it). Download `https://github.com/pyodide/pyodide/releases/download/<ver>/pyodide-<ver>.tar.bz2` (≈ 337 MB; full distribution) into `.cache/pyodide/` (verify checksum if the release publishes one; skip if cached), then extract **only**: the core runtime files (`pyodide.mjs`, `pyodide.js`, `pyodide.asm.js`/`.mjs`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`, and anything else `loadPyodide` fetches at startup in this version) and the wheels for `nltk` **plus its transitive dependencies resolved from `pyodide-lock.json`** into `web/public/pyodide/`. Print the file list and total MB. (`pyodide-core-<ver>.tar.bz2`, 6.8 MB, has the core only — you may use it for the core files and pull only the needed wheels out of the full tarball.)
3. `web/src/nlp-worker.js` (module worker): `const { loadPyodide } = await import(/* @vite-ignore */ new URL("/pyodide/pyodide.mjs", self.location.origin).href)`; `loadPyodide({ indexURL: "/pyodide/" })`; `await pyodide.loadPackage("nltk")` (served locally via the lock file); fetch `/nltk_data/nltk_data.zip` and `pyodide.unpackArchive(buf, "zip", { extractDir: "/nltk_data" })`; load `nlp_runtime.py` source via `import.meta.glob("./py/nlp_runtime.py", { query: "?raw", import: "default", eager: true })` (tolerates absence in W1), run it, call `setup("/nltk_data")`. Message protocol `{id, type: "init"|"analyze"|"vader", payload}` → `{id, ok, result|error, progress?}`; progress events during init (`{stage: "pyodide"|"nltk"|"data"|"ready", pct}`); convert results with `toJs({ dict_converter: Object.fromEntries })` and destroy proxies.
4. `web/src/nlp-client.js` (interface §2.1): one lazily created worker (`new Worker(new URL("./nlp-worker.js", import.meta.url), { type: "module" })`), promise map by id, `initNlp({onProgress})` idempotent, `analyze`, `vader`, `isNlpReady`.
5. `web/scripts/smoke-pyodide.mjs`: in Node 22, `loadPyodide({ indexURL: <abs path to web/public/pyodide/> })`, `loadPackage("nltk")` from the local files, unpack `web/public/nltk_data/nltk_data.zip` to `/nltk_data`, run `web/src/py/nlp_runtime.py` if it exists (else a 5-line inline equivalent), and print `analyze("Where is the train station? The room was dirty.", "en")`. Exit non-zero on failure. This proves the self-hosted set is complete.
6. `tests/test_fetch_nltk_data.py`: the zip contains exactly the required paths; manifest validates its own shape.

**Done-test:**
- `.venv/bin/python -m scripts.fetch_nltk_data && .venv/bin/python -m scripts.fetch_pyodide` → both succeed; rerun skips quickly; report sizes (target: `web/public/pyodide/` ≤ 20 MB, `nltk_data.zip` ≤ 2 MB).
- `node web/scripts/smoke-pyodide.mjs` → prints sentences, tokens and a VADER dict; no network needed (run it once with `HTTPS_PROXY=http://127.0.0.1:9` to prove it does not fetch remotely).
- `.venv/bin/python -m pytest tests/test_fetch_nltk_data.py -q` → pass.
- `grep -R "jsdelivr\|unpkg\|cdn\." web/src/nlp-worker.js web/src/nlp-client.js` → nothing.
- Measure and report init time in Node (rough proxy for browser cold start).

**Constraints:** no CDN: `indexURL` must be `/pyodide/`; no `micropip.install()` and no `nltk.download()` at runtime. Cite: https://pyodide.org/en/stable/usage/downloading-and-deploying.html, https://pyodide.org/en/stable/usage/loading-packages.html, https://pyodide.org/en/stable/usage/webworker.html, https://pyodide.org/en/stable/usage/api/js-api.html#pyodide.unpackArchive, https://www.nltk.org/data.html. No git writes; no pip/npm installs (you may `npm --prefix web` nothing; the smoke script uses only files in `web/public/pyodide/`). End with the §2 handoff note (next owners: frontend-engineer, qa-engineer, netlify-build-engineer — include the size table and the header needs, e.g. `application/wasm`).

---

### PROMPT: frontend-engineer (W1)

You are `frontend-engineer` (Fern). Task **W1-FE — the Vite app: Translate, Phrasebook, Insights, Evaluation & How it works, and Resources pages**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; D8/D9, the §2.1 browser interfaces and the **test ids** are binding), doc 07 "Pages" and "Runtime request flow", and every schema in `schemas/` (you consume all of them). Other experts write `translator.js`, `mt-worker.js`, `entities.js` (MT), `nlp-client.js`, `nlp-worker.js` (PYO), `py/nlp_runtime.py` (NLTK) and `content/evaluation.js` (EVAL) **in parallel** — do not create those files.

**Outputs (you own):** `web/index.html`, `web/src/main.js`, `web/src/router.js`, `web/src/pages/{translate,phrasebook,insights,evaluation,resources}.js`, `web/src/components/**`, `web/src/charts.js`, `web/src/data.js`, `web/src/resources.js`, `web/src/styles.css`, `web/public/favicon.svg`, `web/scripts/copy-fixtures.mjs`.

**Requirements:**
1. **Shell:** header with app name "Traveler Translator", nav links (test ids `nav-translate` … `nav-resources`, **Resources included**), `<main>` with `aria-live` region for async status, and a footer with "Resources" (`footer-resources`), "GitHub" (`footer-github` → https://github.com/Digitalbuilder2026/NLPFinal2026), credits line "Built with NLTK, spaCy, OPUS-MT, Transformers.js, Pyodide — all served from this site". Hash router (`#/translate` default). Each page sets `document.title`.
2. **Lazy optional modules:** load the parallel modules with `const mods = import.meta.glob(["./translator.js", "./entities.js", "./nlp-client.js", "./content/evaluation.js"])` (lazy) and call them on first use; if a module is missing, show a friendly "component not built yet" message instead of crashing. This keeps `npx vite build` green in W1 and gives lazy loading later.
3. **Translate page** (doc 07 runtime flow): direction select (6 directions, `direction-select`) + `swap-button`; textarea `source-text` (≤ 500 chars, `char-counter`); `translate-button`; status lines `nlp-status` (Pyodide/NLTK loading progress) and `mt-status` (model download progress with MB). Flow: `initNlp` → `analyze(text, srcLang)` → sentences → `translateSentences(sentences, dir, {mask: true, gazetteer})` → output `translation-output` with protected entities highlighted (`entity-highlight`, label tooltip). Analysis panel `analysis-panel`: sentences, tokens (stopwords dimmed), VADER (`vader-score`; for X→EN run `vader()` on the English output — say "VADER (English pivot)"), tone warning `tone-warning` when compound ≤ -0.5, word breakdown `word-breakdown` from `lemmas_<lang>.json` (lemma, POS, morph; "not in lexicon" for unknowns), phrasebook match by lemma overlap (`phrasebook-match`, with parse `<img src="/data/svg/pNNN.svg" alt="dependency parse of …">`). Label clearly "NLTK (live, in your browser)" vs "spaCy (precomputed at build time)" vs "OPUS-MT (in your browser)". Warm up the selected pair on idle (`preload`).
4. **Phrasebook page:** search box (`phrasebook-search`) matching words or lemmas, category filter (`phrasebook-category`), cards (`phrasebook-entry`) with EN + ES/IT/FR (`lang` attributes on each), noun chunks, source badge (collocation / NER / curated + evidence count), parse SVG via `<img loading="lazy">`.
5. **Insights page:** city select (`insights-city-select`); sections: top words (`insights-top-words`, bar chart), key phrases (`insights-key-phrases`, LR/PMI), praise vs complaint phrases (two columns), VADER summary (mean compound, label counts, correlation with score), hotel brands (`insights-brands`), landmarks + transport (`insights-landmarks`), statistical NER entities, aspects with sentiment (`insights-aspects`: diverging bar of `mean_compound`, count), aspect pairs ("dirty bathroom"). Badge each section NLTK or spaCy.
6. **Evaluation & How it works page:** BLEU per direction bar chart (`eval-bleu-chart`, plus chrF if present, test set label and `notes`), VADER confusion matrices as heatmap tables (`eval-confusion`, accuracy, macro-F1, per-label), masking ablation table/chart (`eval-ablation`) + examples, gazetteer coverage, an inline SVG architecture diagram (build vs runtime, doc 07), and the text from `content/evaluation.js` (method, limitations, credits/licenses) when present.
7. **Resources page** (`resources-list`, each link `resource-link`, `target="_blank" rel="noopener noreferrer"`), data-driven from `web/src/resources.js` (`export const resources = [{group, items:[{title, url, note}]}]`). Groups and links (verify each URL returns 200/3xx with `curl -sI -o /dev/null -w "%{http_code}"`; replace any dead link with the current official page and note it):
   - **Project & step-by-step guide:** GitHub repo https://github.com/Digitalbuilder2026/NLPFinal2026 ; Step-by-step guide (README: local build + Netlify deploy) https://github.com/Digitalbuilder2026/NLPFinal2026#readme ; Project docs folder https://github.com/Digitalbuilder2026/NLPFinal2026/tree/main/docs ; Architecture (doc 07) …/blob/main/docs/07-all-netlify-exam-architecture.md ; Build plan (doc 08) …/blob/main/docs/08-build-plan.md.
   - **NLTK:** https://www.nltk.org/ ; tokenize https://www.nltk.org/api/nltk.tokenize.html ; VADER https://www.nltk.org/api/nltk.sentiment.vader.html ; collocations https://www.nltk.org/howto/collocations.html ; BLEU https://www.nltk.org/api/nltk.translate.bleu_score.html ; NLTK data https://www.nltk.org/data.html.
   - **spaCy:** https://spacy.io/usage ; EntityRuler https://spacy.io/api/entityruler ; linguistic features (noun chunks, parsing, lemmas) https://spacy.io/usage/linguistic-features ; displaCy https://spacy.io/usage/visualizers ; model cards: https://spacy.io/models/en#en_core_web_sm , https://spacy.io/models/es#es_core_news_sm , https://spacy.io/models/it#it_core_news_sm , https://spacy.io/models/fr#fr_core_news_sm ; model releases https://github.com/explosion/spacy-models/releases.
   - **Browser runtime:** Pyodide https://pyodide.org/en/stable/ (+ loading packages, downloading & deploying) ; Transformers.js https://huggingface.co/docs/transformers.js/index (+ env API https://huggingface.co/docs/transformers.js/api/env) ; ONNX Runtime Web https://onnxruntime.ai/docs/tutorials/web/ ; Vite https://vite.dev/guide/ (+ Web Workers https://vite.dev/guide/features.html#web-workers).
   - **Translation models:** MarianMT docs https://huggingface.co/docs/transformers/model_doc/marian ; OPUS-MT https://github.com/Helsinki-NLP/Opus-MT ; the 6 model cards `https://huggingface.co/Helsinki-NLP/opus-mt-<dir>` and the 6 ONNX ports `https://huggingface.co/Xenova/opus-mt-<dir>`.
   - **Build-time Python:** huggingface_hub downloads https://huggingface.co/docs/huggingface_hub/guides/download ; pandas https://pandas.pydata.org/docs/ (+ read_parquet) ; scikit-learn metrics https://scikit-learn.org/stable/modules/model_evaluation.html ; PyTorch CPU install https://pytorch.org/get-started/locally/.
   - **Netlify:** file-based configuration https://docs.netlify.com/build/configure-builds/file-based-configuration/ ; build image software https://docs.netlify.com/build/configure-builds/available-software-at-build-time/ ; Python & Node versions / dependencies https://docs.netlify.com/build/configure-builds/manage-dependencies/ ; environment variables https://docs.netlify.com/build/environment-variables/overview/ ; custom headers (verify current URL) ; build plugins https://docs.netlify.com/build/build-plugins/.
   - **Testing:** Playwright https://playwright.dev/docs/intro (+ network https://playwright.dev/docs/network) ; pytest https://docs.pytest.org/en/stable/ ; JSON Schema 2020-12 https://json-schema.org/draft/2020-12.
   - **Datasets:** 515K Hotel Reviews (HF) https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe ; (Kaggle original) https://www.kaggle.com/datasets/jiashenliu/515k-hotel-reviews-data-in-europe ; Tatoeba https://tatoeba.org/en/downloads ; Tatoeba MT (HF) https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt.
   External links are plain anchors only (user navigation); the page must not fetch anything from them (no favicons, previews or embeds).
8. **Data:** `web/src/data.js` fetches `/data/<file>.json` once and caches; checks `version` starts with `1.`; graceful empty/error states. `web/scripts/copy-fixtures.mjs` copies `schemas/examples/*.example.json` into `web/public/data/` (`gazetteer.json`, `phrasebook.json`, `insights.json`, `eval.json`, `lemmas_en.json`, `lemmas_es.json`, and `lemmas_it.json`/`lemmas_fr.json` derived from the es example with `lang` changed) and writes placeholder SVGs `svg/p001.svg…p005.svg`; it **refuses to overwrite** real build outputs (if `web/public/data/insights.json` exists and its `corpus.revision` ≠ `"SYNTHETIC-EXAMPLE"`, exit 0 with a message) unless `--force`.
9. **Quality:** semantic HTML, labels for every control, visible focus, keyboard-usable, color contrast AA, `lang` attributes for ES/IT/FR text, responsive down to 360 px, no external fonts/images/scripts, charts as inline SVG with `<title>`/`aria-label` and a data table fallback. Keep the JS bundle small (Transformers.js only loads in the MT worker).

**Done-test:**
- `npm --prefix web run fixtures && cd web && npx vite build` → succeeds (prebuild is skipped because you call vite directly).
- `npx vite preview --port 4173` and check with `curl` that `/`, `/data/insights.json` serve; describe what each page shows with fixture data (you may take no screenshots; QA owns Playwright).
- `grep -RnE "https?://" web/src | grep -v "web/src/resources.js"` shows only the GitHub footer link (no runtime URLs).
- All Resources links checked with curl; report any non-200.

**Constraints:** no new npm dependencies (package.json is frozen in W1; request in handoff if truly needed). Cite Vite docs for `import.meta.glob` (https://vite.dev/guide/features.html#glob-import), public dir (https://vite.dev/guide/assets.html#the-public-directory) and workers. No git writes. End with the §2 handoff note (next owners: qa-engineer, evaluation-analyst).

---

### PROMPT: qa-engineer (W1)

You are `qa-engineer` (Quinn). Task **W1-QA — contract tests, static compliance tests, and the Playwright E2E + network-audit suite**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; the **test ids** in §2.1 are your selectors), `knowledge/orchestrator/03-compliance-checklist.md`, and every file in `schemas/` + `schemas/examples/`. Other experts write the app and scripts in parallel; you write tests that will pass once they finish, and that pass on the examples now.

**Outputs (you own):** `pytest.ini`, `tests/conftest.py`, `tests/test_contracts.py`, `tests/test_static_compliance.py`, `tests/e2e/**`.

1. `pytest.ini`: `testpaths = tests`, `pythonpath = .`, markers `slow` (network/models) and `build` (needs real build outputs), `addopts = -m "not slow"`; ignore `tests/e2e`.
2. `tests/conftest.py`: repo-root fixtures (`root`, `schemas` loader, `validator(name)` with Draft 2020-12 + FormatChecker), sets `NLTK_DATA` default to `.cache/nltk_data`. Don't define fixtures other agents' tests would need to import (they are self-contained).
3. `tests/test_contracts.py`:
   - every `schemas/*.schema.json` is a valid 2020-12 schema; every `schemas/examples/*.example.json` validates against its schema; negative cases (missing `version`, bad `generated_at`, wrong label, bad svg path, raw extra field) fail.
   - when real outputs exist under `web/public/data/` (`gazetteer.json`, `insights.json`, `phrasebook.json`, `eval.json`, `lemmas_{en,es,it,fr}.json`), validate them; else `pytest.skip`. Extra checks: each file < 1 MB; every phrasebook `svg` exists and starts with `<svg`; phrasebook ids unique; gazetteer `(text.lower(), label)` unique; insights has all 3 cities with non-empty `top_words`, `key_phrases`, `aspects` and ≥ 1 of `brands`/`landmarks`; eval has 6 directions; **no raw review text**: no string in insights/gazetteer > 200 chars and no sentence from `build/sample.json` (if present, check 200 random ones) appears in any `web/public/data` file.
   - `build/sample.json` (if present) validates against `sample.schema.json`.
4. `tests/test_static_compliance.py` (doc-07 checklist as code, over `web/src/**`, `netlify.toml`, `scripts/**`): no `cdn.jsdelivr.net`, `unpkg.com`, `huggingface.co`, `googleapis`, `fonts.` URLs in `web/src` (allow `web/src/resources.js`, which only holds user-facing links); `allowRemoteModels` never `true` and set `false` in the MT worker; `localModelPath` = `/models/`; `wasmPaths` = `/ort/`; Pyodide `indexURL` = `/pyodide/`; no `micropip.install` / `nltk.download` in `web/`; no `netlify/functions` dir and no `[functions]` in `netlify.toml`; no `HF_TOKEN` string in `web/`; `.gitignore` covers the generated dirs. (Do **not** grep `web/dist` for `huggingface.co`/`jsdelivr` — Transformers.js bundles those strings as unused defaults; the runtime audit is the real gate.)
5. `tests/e2e/` — its own npm project (so `web/package.json` stays untouched): `package.json` (exact-pinned `@playwright/test`), `playwright.config.js` (`webServer: { command: "npm --prefix ../../web run preview", url: "http://127.0.0.1:4173", reuseExistingServer: true, timeout: 120000 }`, Chromium project, generous timeouts for model loading, `retries: 0`), specs:
   - `nav.spec.js`: all 5 pages render via header links; **Resources linked from header and footer**; footer GitHub link correct.
   - `resources.spec.js`: ≥ 30 `resource-link`s, all `https://`, includes the repo URL, the `#readme` guide link, nltk.org, spacy.io (4 model cards), pyodide.org, transformers.js, onnxruntime.ai, netlify docs, playwright.dev, docs.pytest.org, both dataset links.
   - `phrasebook.spec.js`, `insights.spec.js`, `evaluation.spec.js`: data renders (entries > 0, city switch changes content, BLEU chart has 6 bars, confusion matrix present).
   - `translate.spec.js` (`@slow` tag): NLTK worker reaches ready and analyzes "The room was dirty and the staff were rude." with a `tone-warning`; EN→ES of "Where is the train station near La Rambla?" outputs non-empty Spanish and keeps "La Rambla" highlighted; one X→EN direction works.
   - `network-audit.spec.js` + a shared fixture used by **all** specs: record every request (`page.on("request")`, workers included — use `context.on("request")` / service-worker-free context) and fail if any URL's origin ≠ `http://127.0.0.1:4173` (allow `data:` and `blob:`). Visit every page and run one translation. Print a summary (count by path prefix: `/models/`, `/ort/`, `/pyodide/`, `/nltk_data/`, `/data/`).
6. Install: `npm --prefix tests/e2e install` and `npx --prefix tests/e2e playwright install chromium`. If the browser download is blocked by the proxy, read `/root/.ccr/README.md`, try the documented fix, otherwise check for a system Chromium/Chrome and use `channel`/`executablePath` via an env var `PW_CHROMIUM_PATH`; report what works.

**Done-test:**
- `.venv/bin/python -m pytest tests/test_contracts.py tests/test_static_compliance.py -q` → examples pass; build-output tests skip cleanly where outputs are missing; static checks either pass or fail only on files not written yet (list them).
- `npx --prefix tests/e2e playwright test --list` lists all specs; Chromium launches (`npx --prefix tests/e2e playwright test nav.spec.js` against a fixture build if FE has finished, otherwise report it as pending).

**Constraints:** cite https://docs.pytest.org/en/stable/, https://python-jsonschema.readthedocs.io/, https://playwright.dev/docs/test-webserver, https://playwright.dev/docs/network, https://playwright.dev/docs/api/class-browsercontext#browser-context-event-request. No git writes; no edits outside your files. End with the §2 handoff note (next owner: netlify-build-engineer W3a, then qa-engineer W3b).

---

### PROMPT: evaluation-analyst (W1)

You are `evaluation-analyst` (Evelyn). Task **W1-EVAL — the evaluation script, the traveler test set and the Evaluation page copy**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; D6 binding), `schemas/eval.schema.json` and `schemas/examples/eval.example.json`, and your knowledge notes on E1–E4. The modules you call (`scripts/nlp/nltk_part.py` by NLTK, `scripts/mt/marian.py` + `scripts/mt/masking.py` by MT) are being written **in parallel** with the interfaces in §2.1 — code against those interfaces and stub them in tests.

**Outputs (you own):**
1. `scripts/eval/traveler_pairs.json` = `{"version":"1.0.0","note":"hand-written by the project team; references reviewed by mt-engineer","pairs":[{"id":"t001","en","es","it","fr","entities":{"en":[...],"es":[...],"it":[...],"fr":[...]}}]}` — **≥ 60** short traveler sentences (hotel, transport, food, directions, problems), natural polite register (usted / Lei / vous), correct accents and punctuation (¿…?, French space before ? and !). **≥ 45** contain ≥ 1 named entity from Barcelona/Milan/Paris (landmarks, stations, hotel brands — e.g. La Rambla, Sagrada Familia, Duomo, Milano Centrale, Gare de Lyon, Eiffel Tower, NH, Novotel), with the gold entity strings as they should appear in each language (often unchanged; e.g. "Eiffel Tower" ↔ "Torre Eiffel" ↔ "Tour Eiffel" — record the expected form). Total EN entity mentions ≥ 60 (used for gazetteer coverage E4).
2. `scripts/evaluate.py` → `web/public/data/eval.json` via `write_json(..., schema="eval")`:
   - **E1 BLEU:** for each of the 6 directions translate the test set with `marian.translate` (no masking) and compute `nltk_part.corpus_bleu_score` and `corpus_chrf_score`. Test set = Tatoeba (`build/tatoeba_pairs.json`, if not skipped; X→EN uses reversed pairs) with traveler BLEU in `traveler_bleu`; otherwise traveler pairs only and a `notes` entry: "HF_TOKEN not set: Tatoeba skipped; BLEU on N hand-written traveler pairs." Add the Tatoeba contamination caveat when used.
   - **E2 VADER:** segment level — balanced sample (`SEED`) of up to 1,000 non-empty positive fields + 1,000 negative fields from `build/sample.json`; gold = field; prediction rule `compound >= 0.05 → pos else neg` (state it in `rule`). Review level — all reviews, gold = `score_label`, prediction with thresholds ±0.05 on `positive_text + " " + negative_text`, 3 classes. Use `sklearn.metrics` (`confusion_matrix(labels=...)`, `accuracy_score`, `precision_recall_fscore_support`, macro-F1); rows = gold.
   - **E3 masking ablation:** for each direction, the entity-bearing traveler sentences (source side in the source language): condition A `marian.translate` unmasked; condition B `masking.translate_with_masking` with `web/public/data/gazetteer.json` entries. Metrics per `ablation_row` (entity preservation = gold target-language entity string found verbatim, case-insensitive; placeholder survival; fallback rate; BLEU for both). Up to 12 short `examples` where the conditions differ (our own sentences only — never review text).
   - **E4 gazetteer coverage:** recall of the gazetteer on the EN gold entity mentions: with all entries (`recall_with_ruler`) vs only `source in {"ner","dataset"}` (`recall_ner_only`); `by_label` from the gazetteer stats.
   - `models` from `marian.model_label` + browser ids (`marian.BROWSER_IDS`/`BROWSER_REVISIONS`, "q8"), `git_commit` from `common.git_commit()`, `timing_seconds` per experiment. `EVAL_MAX_PAIRS` caps per-direction sets. Skip if inputs, model revisions and code are unchanged (hash stamp in `.cache/eval/`), `--force` to rerun. Budget: ≤ 4 min on 4 CPUs.
3. `web/src/content/evaluation.js` exporting `method` (short paragraphs: what E1–E4 measure and how; plain language, define BLEU, chrF, VADER compound, ablation on first use), `limitations` (VADER is English-only → pivot for X→EN; sm-model NER accuracy; gazetteer coverage; Tatoeba contamination / hand-written references written by the team; BLEU from PyTorch build models vs. quantized browser models; reviews are English so ES/IT/FR lexicons are small), and `credits` = `[{name, role, license, url}]` for NLTK, spaCy + 4 models, OPUS-MT/MarianMT, Xenova ONNX ports, Transformers.js, ONNX Runtime Web, Pyodide, Vite, the 515K dataset (license as stated on its card), Tatoeba (CC BY 2.0 FR), scikit-learn, pandas. Verify each license on the official page; cite in the handoff.
4. `tests/test_evaluate.py`: with monkeypatched `marian.translate` (identity or dictionary stub), `schemas/examples/sample.example.json` and `schemas/examples/gazetteer.example.json` in a tmp dir, the script produces a schema-valid `eval.json` in both the with-Tatoeba and no-token paths; confusion matrix sums equal `n`.

**Done-test:**
- `.venv/bin/python -m pytest tests/test_evaluate.py -q` → pass.
- If `scripts/mt/marian.py`, `scripts/nlp/nltk_part.py` and `build/sample.json` already exist when you finish, run `.venv/bin/python -m scripts.evaluate --force` with `EVAL_MAX_PAIRS=20` against `schemas/examples/gazetteer.example.json` (copy it to `web/public/data/gazetteer.json` **only if that file does not exist**) and report the numbers; otherwise state "real run pending W3a".

**Constraints:** every number on the Evaluation page must come from `eval.json`. No raw review text in `eval.json`. Cite: https://www.nltk.org/api/nltk.translate.bleu_score.html, https://www.nltk.org/api/nltk.translate.chrf_score.html, https://scikit-learn.org/stable/modules/model_evaluation.html, https://www.nltk.org/api/nltk.sentiment.vader.html. No git writes; no pip installs. End with the §2 handoff note (next owners: mt-engineer review R4, frontend-engineer).

---

### PROMPT: netlify-build-engineer (W1)

You are `netlify-build-engineer` (Bruno). Task **W1-BUILD — Netlify caching, limits research and the pipeline script**, running in parallel with eight experts. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply) and your W0 handoff (files you already wrote). You own `netlify.toml`, `scripts/netlify_build.sh`, `netlify/plugins/build-cache/**` in this wave (not `requirements.txt`/`web/package.json` — frozen in W1).

**Goals:**
1. **Build cache between Netlify builds** without an npm root package: a local build plugin `netlify/plugins/build-cache/{manifest.yml,index.js}` using `utils.cache.restore/save` (`onPreBuild` restore, `onPostBuild` save) for `.cache/` (HF, pip, pyodide tarball, nltk_data, mt/eval caches) and `web/public/models/`, `web/public/pyodide/`. Register it in `netlify.toml` with `[[plugins]] package = "./netlify/plugins/build-cache"`. Verify on the official docs that local plugins need no install step and how `utils.cache` handles directories; cite.
2. **Limits research (write findings into the handoff, not a file):** current Netlify limits relevant to us — build timeout, max size per deployed file and per deploy (we ship ≈ 680 MB of ONNX in files up to ≈ 60 MB), deploy upload dedupe by SHA, free-plan credits/bandwidth. Cite the docs pages. If a hard per-file limit < 60 MB exists, propose the fallback (fewer pairs, or a different quantization) for the orchestrator.
3. **`scripts/netlify_build.sh` v1:** run the network-bound fetch steps (`fetch_models`, `fetch_pyodide`) in the background in parallel with the CPU-bound Python steps and `wait` for them before the contract gate; propagate failures (`wait <pid>` exit codes); timing table; `--skip-python`, `--only <step>`, `--fresh` (delete `web/public/{data,models,pyodide,nltk_data,ort}` and `build/` but keep `.cache/`). On Netlify, put caches under the repo `.cache/` (restored by the plugin). Never echo `HF_TOKEN`; print only whether it is set.
4. **`netlify.toml` v1:** headers as in W0 plus `Content-Type: application/wasm` checks for `/ort/*.wasm` and `/pyodide/*.wasm`; `X-Content-Type-Options: nosniff`; a strict but working `Content-Security-Policy` is **optional** — if you add one it must allow `'wasm-unsafe-eval'`, workers (`worker-src 'self' blob:`), `connect-src 'self'` and nothing external; document it. `[context.deploy-preview]` same command. No functions, no external redirects.

**Done-test:**
- `bash -n scripts/netlify_build.sh`; `bash scripts/netlify_build.sh --only fetch_nltk_data` works once PYO's script exists (else report pending).
- `npx --yes netlify-cli@<pinned> build --dry` is **optional** (only if it works offline-ish in the container; do not log in, do not deploy).
- Handoff contains the limits table with links and a go/fallback recommendation for D7.

**Constraints:** cite https://docs.netlify.com/build/build-plugins/create-plugins/ (verify URL), https://docs.netlify.com/build/configure-builds/file-based-configuration/, the headers docs and the limits pages you used. No git writes; no secrets. End with the §2 handoff note (next owner: orchestrator for D7 decision; you again in W2).

---

### PROMPT: data-engineer (W2)

You are `data-engineer` (Dana). Task **W2-DATA — the composer `scripts/build_nlp.py` (NLTK + spaCy → insights, gazetteer, phrasebook base, SVGs)**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 (Step 0 and shared rules in §2 apply; D1, D2, D5 binding), the W1 handoff notes pasted below by the main session, `scripts/nlp/nltk_part.py`, `scripts/nlp/spacy_part.py`, `scripts/data/phrases_seed.json`, and the schemas `insights`, `gazetteer`, `phrasebook`. You own `scripts/build_nlp.py` and `tests/test_build_nlp.py` (and may fix your W1 files).

**Steps in `build_nlp.py`:**
1. Load `build/sample.json` (validate with schema `sample`). Group reviews by city.
2. Per city: `nltk_part.city_nltk_block`, `nltk_part.city_vader_block`; `n_reviews`, `avg_reviewer_score` (2 dp).
3. `nlp = spacy_part.load("en")`; `spacy_part.analyze_corpus(nlp, reviews, sentiment_fn=lambda s: nltk_part.vader(s)["compound"])` → per-city `spacy` blocks + `entity_counts`.
4. Write `web/public/data/insights.json` (schema `insights`; `corpus` from the sample `source`/`params`; `models.nltk` = `nltk.__version__`, `models.spacy` = `spacy_part.model_id(nlp)`, `vader_thresholds`).
5. `spacy_part.build_gazetteer_entries(entity_counts, reviews)` → `web/public/data/gazetteer.json` (schema `gazetteer`, `placeholder_format: "XENT{n}X"`, `models`, `stats`).
6. Phrasebook base: `colls = nltk_part.mine_collocations(all_reviews)`; for each seed phrase (file order), if any keyword equals/contains a mined term → `source: "collocation:<term>"`, `evidence: {term, count, city: null}`, else `"curated"`. Then for each city add ≤ 3 templated phrases from its top LANDMARK/TRANSPORT entities ("How do I get to {X}?", "Is {X} far from here?", "Which metro line goes to {X}?" — pick a sensible template per label; skip entities whose text already appears in a phrase) with `source: "ner:<X>"`, `evidence: {term: X, count, city}`. Assign stable ids `p001…` in that order, ≤ 120 entries. For each: `spacy_part.phrase_info` → `lemmas`, `noun_chunks`; `spacy_part.dep_svg` → `web/public/data/svg/pNNN.svg` (delete stale SVGs first). Write `build/phrasebook_base.json` = `{"version","generated_at","categories","entries":[… without translations]}` (validate by adding dummy translations in memory against the `phrasebook` schema).
7. `Timer` per step; total target ≤ 4 min on 4 CPUs with 3 × 3000 reviews. Skip if `build/sample.json`, the two part modules, the seeds and patterns are unchanged (hash stamp in `.cache/build_nlp.stamp`), `--force` to rerun.
8. `tests/test_build_nlp.py`: run `main()` on `schemas/examples/sample.example.json` in a tmp dir (monkeypatch paths) → insights/gazetteer validate, base has ≥ 1 collocation or curated entry, SVG files exist.

**Done-test:**
- `.venv/bin/python -m scripts.build_nlp --force` on the real sample → `insights.json`, `gazetteer.json`, `svg/*.svg`, `build/phrasebook_base.json`; all validate; sizes < 1 MB; report timings, entry counts by source/label, and the top 5 brands/landmarks/aspects per city.
- `.venv/bin/python -m pytest tests/test_build_nlp.py tests/test_contracts.py -q` → pass.

**Constraints:** no raw review text in outputs (aggregates only). No git writes; no pip installs. Cite the APIs you call. End with the §2 handoff note (next owners: mt-engineer — phrasebook translation runs next in the pipeline; spacy-expert R5 reviews your use of `spacy_part`).

---

### PROMPT: netlify-build-engineer (W2)

You are `netlify-build-engineer` (Bruno). Task **W2-BUILD — integrate all W1 work into the one-command build**. Repo: `/home/user/NLPFinal2026`. Read `docs/08-build-plan.md` §1–§4 and the W1 handoff notes pasted below (especially every "Requests to other owners → netlify-build-engineer"). You own `requirements.txt`, `web/package.json`, `web/package-lock.json`, `web/vite.config.js`, `netlify.toml`, `scripts/netlify_build.sh`, `netlify/plugins/**`, `.gitignore`, `scripts/common.py` in this wave. The data-engineer is writing `scripts/build_nlp.py` in parallel.

**Tasks:**
1. Apply every dependency/config request from W1 handoffs (pins, vite config changes MT made — keep them, headers PYO/MT asked for). Reinstall `.venv` / `npm --prefix web install` only if requirements changed; keep lockfiles committed-ready.
2. Make sure the pipeline order and module names in `scripts/netlify_build.sh` match the real files; add the contract gate (`python -m pytest tests/test_contracts.py -q -m "not slow"`) before `npm ci`.
3. Dry-run every step that does not depend on `build_nlp.py`: `fetch_nltk_data`, `sample_reviews`, `fetch_tatoeba` (no token), `fetch_models`, `fetch_pyodide`, `npm --prefix web ci`, `npm --prefix web run build` (with fixture data via `npm --prefix web run fixtures` if real data is not there yet). Record each step's time and disk size of `web/dist` (and its biggest files).
4. Verify `web/dist` contains `models/`, `ort/`, `pyodide/`, `nltk_data/`, `data/` copied from `public/`.

**Done-test:** each listed step runs via `bash scripts/netlify_build.sh --only <step>`; `web/dist` builds; timing + size table in the handoff; list anything still blocked by `build_nlp.py`.

**Constraints:** §2 rules; no secrets; no git writes. End with the §2 handoff note (next owner: netlify-build-engineer W3a).

---

### Review prompts (W2a, run all in parallel)

Each reviewer: Step 0 as usual, read `docs/08-build-plan.md` §1–§4, the files under review and the relevant schemas. **Do not edit files.** Run the owner's tests and any quick checks you need (read-only commands, or writes only under `/tmp`). Return findings as a table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, then a verdict (approve / approve with fixes / changes required), then the §2 handoff note with "Next owner: <owner>".

### PROMPT: nltk-expert (R1 review of data-engineer W1)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `scripts/data/sample_reviews.py`, `scripts/data/fetch_tatoeba.py`, `scripts/data/phrases_seed.json`, `scripts/data/DATASETS.md` and their tests. Check: placeholder cleaning (`No Negative` variants), city extraction, determinism (same seed → identical file), score bands, that text is tokenization-friendly (NFC, whitespace), Tatoeba no-token path, and that the phrase seeds' `keywords` are realistic bigrams/trigrams for hotel reviews (spot-check against `build/sample.json` with NLTK `FreqDist`). Reviewed owner: data-engineer.

### PROMPT: evaluation-analyst (R2 review of nltk-expert W1)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `scripts/nlp/nltk_part.py` and `tests/test_nltk_part.py`. Check: collocation finders and measures (likelihood ratio for bigrams, PMI for trigrams with frequency filters), n-grams not crossing sentence/field boundaries, VADER thresholds and the Pearson correlation, praise/complaint phrase mining, `corpus_bleu_score` tokenization and smoothing, `corpus_chrf_score` scale; outputs match the `insights` schema `nltk`/`vader` blocks. Run it on one city of `build/sample.json` and sanity-check the results. Reviewed owner: nltk-expert.

### PROMPT: pyodide-engineer (R3 review of nltk-expert runtime + mt-engineer browser code)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `web/src/py/nlp_runtime.py` (runs in Pyodide: only NLTK + stdlib, no downloads, uses `/nltk_data`, return types convert cleanly with `toJs`) by running `node web/scripts/smoke-pyodide.mjs`; and review `web/src/mt-worker.js`, `web/src/translator.js`, `web/scripts/copy-ort.mjs`, `web/vite.config.js` changes: worker messaging/promise handling, progress events, memory (≤ 2 pipelines), `allowRemoteModels=false`, `localModelPath="/models/"`, `wasmPaths="/ort/"`, that the ORT files copied match the installed onnxruntime-web version, and no hidden CDN defaults remain. Reviewed owners: nltk-expert (runtime), mt-engineer (browser).

### PROMPT: mt-engineer (R4 review of spacy-expert W1 + evaluation-analyst test set)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `scripts/nlp/entity_patterns.json`, `scripts/nlp/spacy_part.py` (`build_gazetteer_entries`, `lexicon`), `scripts/build_lemmas.py` from the masking consumer's view: `mask` flags (no generic words masked), ES/IT/FR variants and `canonical`, Unicode/accents, entries that would break translation. Then review `scripts/eval/traveler_pairs.json` language quality: natural polite ES/IT/FR references, accents, punctuation (¿?, French spacing), entity forms per language; list every sentence you would change and the corrected text. Reviewed owners: spacy-expert, evaluation-analyst.

### PROMPT: spacy-expert (R5 review of mt-engineer masking + data-engineer composer)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `scripts/mt/masking.py`, `web/src/entities.js`, `scripts/mt/masking_cases.json` (run `tests/test_masking.py` and `node web/scripts/test-entities.mjs`): longest match, word boundaries with accents, overlap, case-insensitivity, `mask:false`. Add any missing edge cases as findings. Then review `scripts/build_nlp.py` (W2, written in parallel — review whatever exists when you start; if absent, say so) for correct use of `spacy_part` (pipe batching, ruler before NER, SVG writing, phrase_info). Reviewed owners: mt-engineer, data-engineer.

### PROMPT: nltk-expert (R6 review of pyodide-engineer W1)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review `scripts/fetch_nltk_data.py` (exact nltk_data layout NLTK expects for `punkt_tab`, `stopwords`, `vader_lexicon.zip`; only 4 languages), `scripts/fetch_pyodide.py` (minimal wheel set from `pyodide-lock.json` for `nltk`), `web/src/nlp-worker.js`, `web/src/nlp-client.js`. Run `node web/scripts/smoke-pyodide.mjs` and `tests/test_fetch_nltk_data.py`. Reviewed owner: pyodide-engineer.

### PROMPT: qa-engineer (R7 review of frontend-engineer W1)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Review the whole `web/` app except MT/PYO/NLTK/EVAL files: all §2.1 test ids present, Resources page linked from header and footer with every required link group (§5 FE prompt item 7), no runtime external URLs, accessibility (labels, focus, contrast, `lang` attributes, aria-live), graceful states when optional modules or data are missing, `copy-fixtures.mjs` refuses to overwrite real data. Build with fixtures and run `npx --prefix tests/e2e playwright test nav.spec.js resources.spec.js phrasebook.spec.js insights.spec.js evaluation.spec.js` if Chromium is available. Reviewed owner: frontend-engineer.

### PROMPT: meta-agent (R8 compliance review of the whole tree)

**Rules for this review:** you are the named reviewer agent. Do Step 0 (your knowledge folder, `CLAUDE.md`, doc 07, `docs/08-build-plan.md` §1–§4, relevant `schemas/`). **Do not edit any file** (writes only under `/tmp`). Run the owner's tests and quick read-only checks from `/home/user/NLPFinal2026` with `.venv/bin/python`. Return a findings table `| # | severity (blocker/major/minor) | file:line | finding | suggested fix | doc link |`, a verdict (approve / approve with fixes / changes required), and the §2 handoff note (Next owner: the reviewed owner).
Audit the repository after W1 against `knowledge/orchestrator/03-compliance-checklist.md`, doc 07 and §2 of this plan: runtime hosts, `indexURL`/`wasmPaths`/`localModelPath`/`allowRemoteModels`, no Functions, downloads only in build scripts, no secrets (`HF_TOKEN` never printed/written), `.gitignore` covers generated assets, every file written by its §3 owner only (use `git status` + the ownership table), each agent's handoff has `Knowledge read:` and doc citations. Log findings in your reply (you will write `knowledge/meta-agent/audit-log.md` in W4, not now). Reviewed owners: all.

---

### 5.3 PROMPT TEMPLATE: owner fix round (W2b and W3c)

> You are `<agent>`. Task **<W2b|W3c>-<AGENT> — apply review/test findings**. Repo `/home/user/NLPFinal2026`. Step 0 as usual; read `docs/08-build-plan.md` §1–§4. Findings to address (pasted by the main session): `<table>`. Fix every blocker and major; fix minors when cheap; for anything you reject, explain why with a doc link. Edit only your §3 files. Re-run your done-test from your W1 prompt and the tests named in the findings. End with the §2 handoff note listing each finding → fixed/deferred.

---

### PROMPT: netlify-build-engineer (W3a)

You are `netlify-build-engineer` (Bruno). Task **W3a — the full local build proof**. Repo: `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md` §0–§4 and the W2 handoffs pasted below. You are the only agent running.

1. `bash scripts/netlify_build.sh --fresh 2>&1 | tee /tmp/build-full.log` (no `HF_TOKEN` locally → Tatoeba skipped by design). It must exit 0. If a step fails, diagnose, and either fix it in your files or stop and report the failing step, error excerpt (≤ 30 lines) and the owner (§3) — the main session routes it (W3c).
2. Run it a **second time without `--fresh`** and show that cached steps skip (total time should drop sharply).
3. Report: per-step timing table (first and second run), total time, `du -sh web/dist web/dist/*`, the 10 largest files, whether total build time fits the Netlify budget (≤ 10 min target, 15 min limit) — estimate Netlify time from local numbers + download times, and the contract-gate result.

**Done-test:** `web/dist/index.html`, `web/dist/data/{gazetteer,insights,phrasebook,eval,lemmas_en,lemmas_es,lemmas_it,lemmas_fr}.json`, `web/dist/data/svg/p001.svg`, `web/dist/models/Xenova/opus-mt-{6 dirs}/onnx/*_quantized.onnx`, `web/dist/ort/*.wasm`, `web/dist/pyodide/pyodide.mjs`, `web/dist/nltk_data/nltk_data.zip` all exist. End with the §2 handoff note (next owners: qa-engineer W3b, evaluation-analyst W3b, frontend-engineer W3b, netlify-build-engineer W3b).

---

### PROMPT: qa-engineer (W3b)

You are `qa-engineer` (Quinn). Task **W3b — run the whole test suite against the real build**. Repo: `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md` §0–§4 and the W3a handoff pasted below. `web/dist` is built with real data. Do not rebuild Python outputs.

1. `.venv/bin/python -m pytest -q` (all non-slow) and `.venv/bin/python -m pytest -q -m slow` → report pass/fail counts.
2. `npx --prefix tests/e2e playwright test` (all specs including `@slow` translate and the network audit) against `npm --prefix web run preview`. Report: each spec result, first-translation time for EN→ES, NLTK worker ready time, and the network summary (requests by path prefix; **0 off-origin requests** required).
3. For each failure: file, failing assertion, minimal repro, suspected owner (§3). Do not fix other owners' files; you may fix your own tests only if the test is wrong (explain).

**Done-test:** a pass/fail table; the explicit statement "Network audit: N requests, 0 off-origin" (or the offending URLs). End with the §2 handoff note (next owner: orchestrator for routing).

---

### PROMPT: evaluation-analyst (W3b)

You are `evaluation-analyst` (Evelyn). Task **W3b — check the real `eval.json` and finalize the Evaluation copy**. Repo `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md` §0–§4 and the W3a handoff pasted below. Read `web/public/data/eval.json`, `insights.json`, `gazetteer.json`. Do not rerun the full build.

1. Sanity-check every number (BLEU ranges per direction, confusion matrix sums = n, ablation counts, coverage) and that `notes` explain the no-token path. If something is wrong in `scripts/evaluate.py`, fix it (your file), rerun `.venv/bin/python -m scripts.evaluate --force`, and revalidate with `tests/test_contracts.py`.
2. Update `web/src/content/evaluation.js` so the prose matches the real results qualitatively (no hard-coded numbers — the page reads numbers from `eval.json`), and the limitations reflect what you saw (e.g. which direction is weakest, whether masking helped).
3. Give the orchestrator a 5-line results summary (numbers quoted from `eval.json`, with the git commit).

**Done-test:** `eval.json` validates; `tests/test_evaluate.py` passes; summary delivered. End with the §2 handoff note.

---

### PROMPT: frontend-engineer (W3b)

You are `frontend-engineer` (Fern). Task **W3b — polish the pages with real data**. Repo `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md` §0–§4 and the W3a handoff pasted below. Real data is in `web/public/data/`; do **not** run `npm run fixtures`.

1. `npm --prefix web run build && npm --prefix web run preview`; check each page with the real `insights.json` (long entity names, many aspects), `phrasebook.json` (≈ 100 entries, real SVG sizes), `eval.json` (real notes), lemma lookups; fix layout overflow, empty states, chart scales (negative compound values), and the Translate flow with the real worker/translator modules (switch from `import.meta.glob` to direct dynamic `import()` now that the files exist, keeping lazy loading).
2. Re-verify every Resources link (curl) and the header + footer Resources links.

**Done-test:** `npx vite build` green; bundle size of the main chunk reported; list of fixes. Do not edit others' files. End with the §2 handoff note (next owner: qa-engineer re-run).

---

### PROMPT: netlify-build-engineer (W3b README)

You are `netlify-build-engineer` (Bruno). Task **W3b — write `README.md` with run and deploy steps**. Repo `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md` and the W3a handoff (timings/sizes) pasted below. You own `README.md` (replace the current stub).

Content (plain, step-by-step; this README is the "step-by-step guide" linked from the app's Resources page as https://github.com/Digitalbuilder2026/NLPFinal2026#readme):
1. What it is (one paragraph): traveler translator EN↔ES/IT/FR; NLTK live in the browser via Pyodide, spaCy at build time, OPUS-MT in the browser; no outside servers at runtime. Link doc 07 and doc 08.
2. Repo layout (short tree) and the pipeline diagram (§3 of doc 08).
3. **Run locally:** prerequisites (Python 3.12, Node 22, ~3 GB disk for caches), `bash scripts/netlify_build.sh` (first run time, cached rerun time from W3a), `npm --prefix web run preview`, open http://127.0.0.1:4173; tests: `.venv/bin/python -m pytest -q`, `npm --prefix tests/e2e ci && npx --prefix tests/e2e playwright install chromium && npx --prefix tests/e2e playwright test`. Fast UI-only dev loop with `npm --prefix web run fixtures && npm --prefix web run dev`.
4. **Deploy to Netlify (step by step):** connect the GitHub repo; `netlify.toml` supplies build command and publish dir (`web/dist`), Python 3.12 and Node 22 — leave the UI build settings empty; add `HF_TOKEN` as a secret build environment variable (scopes: Builds) after accepting the Tatoeba dataset terms on Hugging Face (optional: without it, BLEU uses the traveler pairs); trigger a deploy; check the deploy log timing table; open the site and confirm in DevTools → Network that every request goes to the site origin. Deploy previews for PRs. Production deploys from `main`.
5. **Environment variables** table (`HF_TOKEN`, `SAMPLE_PER_CITY`, `SEED`, `EVAL_MAX_PAIRS`).
6. **Size, bandwidth and time risks:** ≈ 680 MB of ONNX models (only quantized files shipped), Netlify limits/credits per your W1 research (with links), first-visit download size per language pair (≈ 112 MB), cache headers, build cache plugin; fallbacks (fewer pairs, smaller sample).
7. Data and licenses (link `scripts/data/DATASETS.md`), credits, and "Android/mobile out of scope".
8. Link to the Resources page and docs.

**Done-test:** every command in the README was actually run in W3a/W3b (or is marked "Netlify only"); links checked with curl. End with the §2 handoff note.

---

### PROMPT: meta-agent (W4 audit)

You are `meta-agent` (Echo). Task **W4 — post-build audit and retro**. Repo `/home/user/NLPFinal2026`. Step 0; read `docs/08-build-plan.md`, `knowledge/meta-agent/03-quality-rubric.md` and all handoff notes pasted below. Score each agent's output with the rubric (correct vs docs, doc-07 compliance, knowledge read, citations, contracted files produced, tests pass). Append dated findings to `knowledge/meta-agent/audit-log.md` (your file). For each recurring problem, propose the smallest fix (knowledge note → skill → agent prompt) — apply knowledge-note fixes only in `knowledge/<agent>/` files if the note is factually out of date (cite the live doc and date); list prompt/skill changes as proposals for the user. End with the §2 handoff note (next owner: orchestrator sign-off).

---

## 6. Orchestrator sign-off and push (main session executes)

1. After each wave: `git add <owned files>` per owner and commit (`<agent>: <task>` messages), on branch `build/traveler-translator`. Never add `.venv/`, `.cache/`, `build/`, `web/public/{data,models,pyodide,nltk_data,ort}`, `web/dist`, `node_modules`.
2. Before merge, run: `git status --porcelain` (clean), `git ls-files | xargs du -ch | tail -1` (repo stays small), `git grep -n "hf_[A-Za-z0-9]\{20,\}"` → nothing.
3. DoD checklist (§0) ticked with evidence from W3a/W3b handoffs: full build exit 0; pytest green; Playwright green; network audit 0 off-origin; README present; Resources page in header + footer.
4. Merge to `main` (`git checkout main && git merge --no-ff build/traveler-translator`) and `git push origin main`. Netlify then builds `main` with `HF_TOKEN` (Tatoeba BLEU). Watch the first Netlify deploy log for the timing table; if it exceeds ~12 min, lower `SAMPLE_PER_CITY` / `EVAL_MAX_PAIRS` via Netlify env vars (no code change).

## 7. Risks and fallbacks

| Risk | Detect in | Fallback (owner) |
|---|---|---|
| Netlify per-file/deploy size limit blocks ≈ 60 MB ONNX / 680 MB total | W1-BUILD research | Fewer pairs or smaller quantization (MT + BUILD; ORC decides) |
| Build > 10 min on Netlify (torch + 6 Helsinki models ≈ 1.8 GB + spaCy) | W3a estimate, first deploy | Lower `SAMPLE_PER_CITY`, `EVAL_MAX_PAIRS`; build cache plugin; as last resort evaluate with the Xenova ONNX models via onnxruntime in Python to drop torch (MT + EVAL, needs ORC approval) |
| Placeholders not surviving OPUS-MT | W1-MT spike | Highlight-only mode for that direction (MT) |
| Playwright browser download blocked | W1-QA | System Chromium via `PW_CHROMIUM_PATH` (QA) |
| Pyodide 314 lacks an `nltk` wheel or needs extra files | W1-PYO smoke | Pin the newest Pyodide release that ships `nltk` (PYO) |
| Gazetteer noise from statistical NER masks common words | R4/R5 | `mask:false` for generic labels, raise `min_ner_count` (SPACY) |
