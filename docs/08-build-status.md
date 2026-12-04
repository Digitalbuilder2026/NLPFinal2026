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

## Update — 2026-12-03 (after resume)
Committed: W1 MT, W1 EVAL, W2 DATA composer, W2b PYO (R6 #4–#9), W2b FE (R7 #1–#7; R7 #8 fixed by MT via extern-wasm condition). Reviews saved: R1, R2, R6, R7.
Running in parallel now:
- W2b DATA (R1 #1–#8 + contraction restoration in clean_text; reruns sample + build_nlp)
- W2b NLTK (R2 #1–#8 + R6 #1/#2/#3/#10)
- W2 BUILD wiring (build_nlp, fetch_models, translate_phrasebook, evaluate; rfc3339-validator; .mjs MIME; HF_HUB_DISABLE_XET; /ort cache header)
- Reviews R3 (pyodide → runtime + MT browser), R4 (mt → spaCy + traveler_pairs), R5 (spacy → masking + composer), R8 (meta compliance)
Next: save R3/R4/R5/R8 to docs/reviews/, launch fix rounds (spaCy from R4, EVAL from R4, MT from R3/R5, QA static-compliance test patterns per R8), then W3a full build.
Measurements: models 738 MB (6 dirs, q8) + ORT 26.9 MB → deploy ≈ 765 MB (size/bandwidth risk; D7 fallback ships 3 pairs). build_nlp 41 s. EVAL with 20 pairs 195 s.
Known: tests/test_static_compliance.py flags huggingface.co link text and object-form wasmPaths (R8 to adjudicate).

## Update — W2/W2b complete, W3a running
All W2 and W2b work committed (DATA ×3, NLTK, SPACY, MT, PYO, FE, QA, EVAL, BUILD). Reviews R1–R8 saved in docs/reviews/.
Orchestrator decisions: plan §2 rule 8 allows object-form wasmPaths; D7 = measured ≈738 MB models + 27 MB ORT; unversioned asset paths use max-age=604800, must-revalidate; descriptive names (Eiffel Tower…) are mask:false (highlight only); contractions restored in data layer.
State: 227 pytest pass (before spaCy rebuild); Playwright fast 15/15, 0 off-origin requests. web/dist ≈ 747 MB.
Step timings (W2, single steps): build_nlp 36–39 s; translate_phrasebook 291 s cold / 10 s cached; evaluate 243 s cold / 23 s cached; npm ci 28 s; vite 1 s. Cold total ≈ 11 min + downloads (over the 10 min target; caches mitigate).
Running: W3a full build (--fresh, then cached rerun, plus build_nlp determinism check).
Next: W3b in parallel (QA full pytest + Playwright incl. @slow + network audit + multi-direction E2E; EVAL check eval.json + copy; FE polish; BUILD README with deploy steps + credits/size risk), W3c fixes, W4 meta audit, push to main.

## RESUME HERE — checkpoint before usage limit (2026-12-03)
Done and committed: W0, W1, W2, W2b (all owners), reviews R1–R8 (docs/reviews/), W3a full local build PASS (docs/reviews/W3a-build-handoff.md), W3b README, W3b FE polish, W3b EVAL (eval.json checked; content stamp), W3c lemma stamp, W3c MT (mask:false spans block nested masks; plan §2.1 amended), W3c FE entity tooltip.
WIP committed as checkpoint (agents may not have finished — re-verify): scripts/nlp/entity_patterns.json, scripts/nlp/spacy_part.py, tests/test_spacy_part.py (spacy-expert W3c: strip leading determiners like "the Westin", "il Duomo" except official names such as "La Rambla"; ensure "Barceló Raval" in gazetteer), tests/e2e/specs/phrasebook.spec.js, tests/e2e/specs/multi-direction.spec.js (qa-engineer W3b: full pytest + Playwright incl. @slow, EN→ES→IT→FR back-to-back, network audit).
Remaining steps:
1. DONE: spacy-expert determiner stripping + Barceló repair committed (291 pytest pass; gazetteer 1327 entries). tests/e2e/specs/zz-dbg.spec.js is a QA debug file — delete it unless QA says otherwise.
2. evaluation-analyst: filter `partial_masks` in scripts/evaluate.py to mask:true spans (`[f for f in found if f.get("mask", True)]`); rerun `.venv/bin/python -m scripts.evaluate --force`; check notes/copy still match.
3. Rebuild: `bash scripts/netlify_build.sh` (fresh container: needs .venv + caches → first run is the cold build; allow ~15 min; HF_HUB_DISABLE_XET=1; NLTK needs NLTK_ALLOW_PROXIED_URLOPEN=1 SSL_CERT_FILE=/root/.ccr/ca-bundle.crt).
3b. frontend-engineer: fix BUG-1 in web/src/pages/translate.js (~lines 182-187): idle warm-up returns early on `!root.isConnected` and never retries (≈1 in 8 loads no Pyodide/model warm-up); retry/defer instead. FLAKE-1: network-audit 'visit every page' once timed out at networkidle — watch.
4. qa-engineer W3b re-run (W3b first run: pytest 254 pass; Playwright 25/25; network audit 64 requests, 0 off-origin; NLTK ready 5.4 s; first translation 3.4–5.9 s, warm 0.8–1.4 s) against the final web/dist: `.venv/bin/python -m pytest -q`, `-m slow`, Playwright all specs incl. @slow (`--trace off`, never `playwright install`), "Network audit: N requests, 0 off-origin".
5. meta-agent W4 audit (plan §5 "PROMPT: meta-agent (W4 audit)"), writes knowledge/meta-agent/audit-log.md.
6. Plan §6 sign-off: git status clean; `git grep -nE "hf_[A-Za-z0-9]{20,}"` empty; DoD ticked; then `git push origin HEAD:main` (user asked to push everything to main). Netlify builds main; check first deploy log time (< 15 min) and size.
Known risks: deploy ≈ 747 MB (models 705 MB); Free plan credits (README §6); Netlify docs links unverified (docs.netlify.com blocked in container).

### Session 2 progress (2026-12-04)
- Container kept caches (.venv, .cache 3 GB, web/public/models), so the rebuild in step 3 is a cached run, not a cold one.
- Running in parallel: step 2 (evaluation-analyst: partial_masks filter + eval rerun) and step 3b (frontend-engineer: BUG-1 idle warm-up fix, verify 12/12 loads).
- Next: when both are committed → step 3 rebuild (`bash scripts/netlify_build.sh`) → step 4 QA + step 5 meta-agent W4 in parallel → step 6 sign-off and `git push origin HEAD:main`.
- Steps 2, 3b, 3 DONE: eval rerun committed (masked BLEU up in every direction; fr-en now 67.5→68.0; partial masks EN1/ES2/IT1/FR1, wide 0); BUG-1 fixed (12/12 loads warm up); rebuild `bash scripts/netlify_build.sh` exit 0 in 27 s (cached).
- Running in parallel: step 4 (qa-engineer final regression incl. @slow, BUG-1 8/8 check, FLAKE-1 ×3) and step 5 (meta-agent W4 audit → knowledge/meta-agent/audit-log.md + stale knowledge notes).
- After both: commit their files, then step 6 sign-off (git status clean, secret grep, repo size, DoD) and `git push origin HEAD:main`.

## SIGN-OFF — 2026-12-04 (build complete)
- Step 4 QA final regression PASS: pytest 291 passed (+1 slow passed); Playwright 25/25 incl. @slow; network audit 62 requests, 0 off-origin; BUG-1 8/8; FLAKE-1 3/3 pass. NLTK ready 4.9 s; first translation 4.4–4.8 s; warm 0.8 s.
- Step 5 meta-agent W4 audit committed (knowledge/meta-agent/audit-log.md; 8 knowledge notes refreshed). Prompt/skill proposals S1–S9, A1, D1, P-ORC listed there for the user to approve; not applied.
- Step 6 checks: git status clean; no hf_ tokens; tracked repo ≈ 1.1 MB; no generated assets tracked; README present; Resources links in header + footer; full build exit 0.
- Pushed to main (fast-forward). Next: watch the first Netlify deploy (build time < 15 min, ~747 MB upload, Tatoeba BLEU with HF_TOKEN).
