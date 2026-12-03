# 08 — Build status (resume file)

Live progress of the build in [08-build-plan.md](08-build-plan.md). If the session's context runs out or a new session starts, **read this file first, then the plan, and continue from "Next steps"**. Work happens on branch `claude/keen-einstein-t8im1n`; `main` gets the merge at the end (W4).

## How to resume in a new session
1. `git fetch origin claude/keen-einstein-t8im1n && git checkout claude/keen-einstein-t8im1n`
2. Read `CLAUDE.md`, `docs/08-build-plan.md` (§1–§5), and this file.
3. Re-create the Python env if missing: `/usr/bin/python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`; web deps: `npm --prefix web ci`; tests: `npm --prefix tests/e2e ci`.
4. Launch the next wave's experts **in parallel** with their `### PROMPT:` blocks from the plan, plus the open items below.
5. After each wave: commit each owner's files separately, push the branch, update this file.

## Environment notes (cloud container)
- Network allowlist was extended for huggingface.co (+ CDN hosts) and download.pytorch.org. cdn.jsdelivr.net/unpkg blocked (and forbidden by doc 07).
- NLTK downloader behind the proxy needs `NLTK_ALLOW_PROXIED_URLOPEN=1 SSL_CERT_FILE=/root/.ccr/ca-bundle.crt` (handled in `scripts/fetch_nltk_data.py`).
- Playwright: browsers preinstalled at `/opt/pw-browsers` for `@playwright/test` 1.63.0 — never `playwright install`.
- No `HF_TOKEN` locally (Tatoeba skipped → traveler pairs). Netlify has it as a secret.

## Wave status
| Wave | Status |
|---|---|
| Plan + schemas (orchestrator) | done, committed |
| W0 env + skeleton (BUILD) | done, committed |
| W1 QA tests | done, committed |
| W1 BUILD cache plugin / build script v1 / headers | done, committed |
| W1 NLTK part + Pyodide runtime | done, committed |
| W1 PYO self-hosted Pyodide + worker | done, committed |
| W1 DATA sample (3×3000), Tatoeba fallback, 86 phrase seeds | done, committed |
| W1 SPACY EntityRuler (476 patterns), aspects, lemmas, SVGs | done, committed |
| W1 FE app, 5 pages, Resources (61 links) | done, committed |
| W1 MT, EVAL | running / see git log |
| W2a review R7 (QA reviews FE) | running |
| W2 DATA composer build_nlp.py | running |
| W2a reviews R1 (DATA), R2 (NLTK), R6 (PYO) | running (started early: inputs ready) |
| W2a composer + wiring + reviews R3, R4, R5, R7, R8 | pending (wait on SPACY, MT, FE, EVAL) |
| W2b fixes | pending |
| W3a full local build | pending |
| W3b QA run, eval check, FE polish, README | pending |
| W3c fixes | pending |
| W4 meta audit + DoD + merge to main | pending |

## Open items carried into W2 (from W1 handoffs)
- **BUILD (W2):** add `rfc3339-validator` to requirements (FormatChecker silently accepts bad date-time otherwise). Headers: `.mjs` served as JavaScript; `/pyodide/*`, `/nltk_data/*` immutable. Cache `.cache/pyodide` (337 MB tarball). Consider dropping `.cache/huggingface` from the Netlify cache if save/restore is slow (`BUILD_CACHE_PATHS`). CSP is Report-Only; promote after E2E shows no violations.
- **NLTK fix:** English stopwords include `no`/`not`, so n-gram complaint phrases lose negation ("not clean" → "clean"). Keep negators in n-gram counting.
- **DATA composer (W2):** call `nltk_part.city_nltk_block` + `city_vader_block` per city, `mine_collocations` over all reviews for seed confirmation; `models.nltk = nltk.__version__`; thresholds from `VADER_POS/VADER_NEG`.
- **FE:** call `initNlp` after first paint (`requestIdleCallback`). QA specs expect: BLEU bars `[data-bar]` ×6; `lang="es|it|fr"` inside `phrasebook-entry`; parse SVG `<img src="/data/svg/…">`; `nlp-status` contains "ready"; `footer-github` exact repo URL; `phrasebook-category` and `insights-city-select` are `<select>`; `vader-score` shows compound; Resources ≥ 30 https links incl. 4 spacy.io/models, the 515K dataset and Tatoeba.
- **Docs:** D3 in the plan and `knowledge/pyodide-engineer/04-self-hosting.md` still mention `fetch_assets.py` (now split).
- **Netlify limits (BUILD research, low confidence):** no per-file cap found for ~60 MB ONNX files; free plan ≈ 300 credits/month, bandwidth 10–20 credits/GB. First real deploy is the D7 spike; fallback = ship 3 pairs first.
- **Pyodide paths are unversioned** with immutable caching → stale cache risk on a version bump.

- **HF downloads in this container:** set `HF_HUB_DISABLE_XET=1` before importing huggingface_hub (Xet host blocked by proxy).
- **DATA:** Tatoeba TSV column layout unverified (gated, no token locally) — verify on first Netlify build; Kaggle CC0 license unverified; `build/tatoeba_pairs.json` has no schema; sample is ~59% `pos` → report VADER per class.

## Measured so far
- NLTK: synthetic 3,000-review city in 3.8 s (budget 20 s).
- Pyodide self-hosted set 14.98 MB; nltk_data.zip 594 KiB; Node cold init ≈ 4.4 s; works offline.
- Sample: 515,738 rows; Barcelona 60,085 / Milan 37,156 / Paris 59,350 after cleaning; parquet rev 8c0e3402…; sampling ≈ 4 s.
- spaCy: 3 cities ≈ 30 s; Barcelona gazetteer 725 entries (full ≈ 1,500). Edit-tree lemmatizers (es/it/fr) need lowercased sentence-initial words (handled). GPE/LOC NER entries are `mask:false`. FE lemma lookup should try both spaCy and NLTK elision splits. Knowledge notes spacy-expert 02/04 show old contract shapes (update later).
- FE guessed shapes of `translateSentences` result, `initNlp` onProgress, `content/evaluation.js` — verify against MT/EVAL modules. Resources: doc 08 link 404 until merged to main; many docs hosts unverifiable from container (proxy).

## Interruption log
- 2026-12-03 ~04:00 UTC: usage limit hit; 7 agents stopped mid-task (MT W1, EVAL W1, DATA W2 composer, PYO W2b fixes, reviews R1/R2/R7). Partial work stayed on disk uncommitted. 18:35 UTC: all 7 resumed in the same session.
