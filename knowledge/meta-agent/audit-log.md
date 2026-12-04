# Audit log

**Sources (official docs, retrieved Dec 2026):**
- (internal)

| Date | Agent | Finding | Fix | Status |
|---|---|---|---|---|
| 2026-12-03 | all | Team created from docs/expert-roster.md | Initial agents, 40 skills, knowledge packs | done |

## 2026-12-04 — W4 post-build audit and retro (meta-agent / Echo)

**Evidence used:** `docs/reviews/R1`–`R8`, `docs/reviews/W3a-build-handoff.md`, `docs/08-build-status.md` (all updates), branch `claude/keen-einstein-t8im1n` reflog (63 entries up to `e00a736`, one commit per owner per task), and spot reads of the code/schemas/node_modules named below. Live docs: huggingface.co reachable (Transformers.js env page, Hub API); docs.netlify.com, www.nltk.org, onnxruntime.ai **blocked** (DNS) → affected notes marked "verified against installed package/repo, 2026-12-04".

**Rubric note:** the individual handoff notes were pasted into chat and never archived, so rubric line 1 ("Knowledge read: …") cannot be scored from evidence. Scores below cover lines 2–7 (correct vs docs, doc-07, contracted files, tests, handoff, scope), max 12; improvement item if < 9.

### Scores

| Agent | Correct | Doc 07 | Files | Tests | Handoff | Scope | /12 | Evidence (main) |
|---|---|---|---|---|---|---|---|---|
| orchestrator | 1 | 2 | 2 | 1 | 2 | 1 | 9 | Plan + schemas + D1–D11, quick rulings (R4 #2, R8, W3c find_entities amendment). But W0 prompt itself prescribed `immutable` on unversioned paths (fixed after R8 #5); doc 07 sketch still shows it; two commits mix owners (`5f21ecb` WIP checkpoint, `eecd9c4` QA + status) |
| meta-agent | 1 | 2 | 2 | 1 | 2 | 2 | 10 | R8 correct ruling (fix the test, not the code). Self-critique: knowledge notes were not refreshed after D2/D3/D7, so 8 notes and 3 skills drifted until this audit |
| netlify-build-engineer | 1 | 2 | 2 | 2 | 2 | 2 | 11 | W3a PASS twice (91 s / 47 s), deterministic build_nlp, README, slim cache list. Netlify facts (credits, plugin install, cache) unverifiable from container; first real deploy still the proof |
| data-engineer | 1 | 2 | 2 | 2 | 2 | 2 | 11 | R1 2 majors (seed keywords off-topic; corpus has no punctuation/apostrophes → contraction loss), R5 #10 stamp ignored code/versions. All fixed W2b; DATASETS.md is exemplary on the mojibake defect |
| nltk-expert | 1 | 2 | 2 | 1 | 2 | 2 | 10 | R2 #1/#2 negation lost, R6 #1/#2 `¿` and Punkt abbreviations, R2 #7 missing tests. Fixed W2b with a 3.9.4↔3.10.4 parity test (good practice) |
| spacy-expert | 1 | 2 | 2 | 2 | 1 | 2 | 10 | Gazetteer mask policy needed three rounds (R4 4 majors, R5 4 majors, W3c article stripping + Barceló). `build_lemmas` had no skip stamp until W3c (rule 10). W3c work was cut by the usage limit and committed as WIP. 291 pytest pass at the end |
| mt-engineer | 1 | 2 | 2 | 2 | 2 | 2 | 11 | R3 #4 LRU eviction race (major), R4 #6 curly apostrophe. Strong self-hosting work: `.asyncify` guard in copy-ort, extern-wasm condition removed the 27 MB duplicate, 29+27 parity cases |
| pyodide-engineer | 2 | 2 | 2 | 1 | 2 | 2 | 11 | R6: no majors on own files; R6 #9 no pytest proving NLTK reads the zip (added). Good reviewer (R3) |
| frontend-engineer | 1 | 2 | 2 | 1 | 1 | 2 | 9 | R7 #1 copy-fixtures could overwrite real data (major); BUG-1 idle warm-up race found only in W3b (fixed, 12/12). Coded against guessed shapes of MT/EVAL modules (status "Measured so far"). 0 off-origin requests throughout |
| qa-engineer | 1 | 2 | 2 | 2 | 2 | 2 | 11 | Static compliance test stricter than the rule (R3 #1–#3, R8 #1–#4). Network audit: 64 requests, 0 off-origin; Playwright 25/25; debug spec `zz-dbg` removed; QA only edited its own spec for the debounce issue |
| evaluation-analyst | 1 | 2 | 2 | 2 | 2 | 2 | 11 | R4 L1–L11 reference errors; `partial_masks` counted `mask:false` spans (fixed W3c); `evaluate` had no skip stamp (W3a). Final eval rerun: masked BLEU up in every direction (status file) |

No agent is below 9/12. Two at the threshold (orchestrator, frontend-engineer) get process proposals, not roster changes.

### Recurring problems (≥ 2 agents) and the smallest fix

| # | Problem | Agents | Smallest fix | Applied? |
|---|---|---|---|---|
| P1 | Knowledge notes/skills not updated after orchestrator decisions (D2 contract shapes, D3 split, D7 cache headers, rule 8 wasmPaths) | META, ORC; notes of SPACY, BUILD, PYO, MT | Knowledge notes fixed (list below). Proposal S9 + process: META refreshes notes in the same wave as any decision | notes: yes; skill: proposal |
| P2 | Rule 10 idempotency missed (stamps ignoring code/versions or missing) | DATA, SPACY, EVAL | Proposal S5 (build-reproducibility skill) | proposal |
| P3 | Corpus properties found late (punctuation-free, ASCII-folded, split contractions, mojibake hotel names) | DATA, NLTK, SPACY, EVAL | Proposal S6 (pandas-parquet-cleaning: profile first) | proposal |
| P4 | Gazetteer masked generic/translatable words | SPACY (3 rounds), EVAL ablation | knowledge/spacy-expert/02 updated with the mask policy; proposal S4 | note: yes |
| P5 | Static compliance scan stricter than doc 07 | QA (ruled in R3/R8) | Proposal S7 (architecture-compliance) | proposal |
| P6 | Unverifiable doc citations (blocked hosts) | BUILD, NLTK, MT, DATA | Rubric note updated: "verified against installed package <ver>, <date>" accepted, re-check later | yes (03-quality-rubric.md) |
| P7 | Handoffs not archived → line 1 unscorable, W3c WIP state had to be reconstructed after the usage limit | ORC | Proposal P-ORC: save each handoff block (incl. first line) to `docs/reviews/<wave>-<agent>.md` or the status file | proposal |
| P8 | Cross-runtime parity (Python↔JS masking, NLTK 3.10.4↔3.9.4) | MT, NLTK | Already solved with shared case files/parity tests; recorded in nltk-expert/02 and proposal S8 | note: yes |

### Knowledge notes fixed (factually out of date)

| File | What was wrong | Verified against |
|---|---|---|
| knowledge/mt-engineer/04-transformersjs-env-self-hosting.md | string `wasmPaths="/ort/"`; no `.asyncify`, extern-wasm, `blob:` factory | live https://huggingface.co/docs/transformers.js/api/env (2026-12-04) + installed @huggingface/transformers 4.3.2, onnxruntime-web 1.31.0-dev.20260914 |
| knowledge/nltk-expert/02-tokenizers.md | "l'hôtel stays one token"; no Pyodide 3.9.4 vs 3.10.4 skew (`Dov'è`); no per-language Punkt abbreviations | installed NLTK 3.10.4 (venv) and 3.9.4 (Pyodide wheel) + `web/src/py/nlp_runtime.py`; nltk.org blocked |
| knowledge/netlify-build-engineer/05-build-time-and-caching.md | `fetch_assets.py`, `.cache/hf`, whole-HF cache; no revalidating headers | repo `netlify.toml`, build-cache plugin, `netlify_build.sh` @ e00a736; docs.netlify.com blocked |
| knowledge/netlify-build-engineer/03-netlify-toml.md | example used `immutable` on unversioned paths | repo `netlify.toml` (plan D7, R8 #5) |
| knowledge/pyodide-engineer/04-self-hosting.md | `fetch_assets.py`; `immutable` on "versioned" `/pyodide/` (path is unversioned) | `scripts/fetch_pyodide.py` (PYODIDE_VERSION 314.0.8), `netlify.toml` |
| knowledge/spacy-expert/04-lemmatization.md | `"version":1`, "top 5,000" | `schemas/lemmas.schema.json`, `scripts/build_lemmas.py` (TOP_VOCAB=3000, EN only) |
| knowledge/spacy-expert/02-entities.md | `landmarks.csv`, `source:"manual"`, `"version":1`, PERSON kept, no mask policy | `schemas/gazetteer.schema.json`, `scripts/nlp/spacy_part.py` |
| knowledge/data-engineer/06-licenses.md | Xenova licence "check each card"; Tatoeba HF tag; `CREDITS.md` (does not exist) | Hub API (live, 2026-12-04): Xenova ports no license tag; Helsinki ×6 apache-2.0; tatoeba_mt `cc-by-2.0`; Dricz apache-2.0; spaCy `meta.json` 3.8.0 |
| knowledge/meta-agent/03-quality-rubric.md | no rule for blocked docs hosts or missing handoffs | — |

### Proposals (not applied; need user/orchestrator approval)

| ID | File | Change |
|---|---|---|
| S1 | .claude/skills/netlify-configuration/SKILL.md:17 | "long immutable Cache-Control" → "`immutable` only on hashed `/assets/*`; unversioned `/models,/pyodide,/ort,/nltk_data` use `max-age=604800, must-revalidate` (plan D7)" |
| S2 | .claude/skills/browser-performance/SKILL.md:17 | same correction as S1 |
| S3 | .claude/skills/transformersjs-onnx-web/SKILL.md:16 | `wasmPaths = "/ort/"` → object `{mjs, wasm}` with the `.asyncify` files from copy-ort; add the `onnxruntime-web-use-extern-wasm` Vite condition and the CSP `blob:` note |
| S4 | .claude/skills/ner-gazetteer/SKILL.md | add: "`mask:true` only for cross-language-invariant proper names; statistical NER, GPE/LOC exonyms, descriptive names and generic words are `mask:false`; strip leading articles except official names" |
| S5 | .claude/skills/build-reproducibility/SKILL.md | add: "skip stamp = sha256 of own code + `common.py` + schema + input *content* + package/model versions + params; test that a second run prints 'skipped'" |
| S6 | .claude/skills/pandas-parquet-cleaning/SKILL.md | add: "profile first (charset/accents, punctuation, apostrophes, placeholders, name columns) and record defects in DATASETS.md before handing off" |
| S7 | .claude/skills/architecture-compliance/SKILL.md | add: "static scans check loading tags (`script/link/img/iframe/source/embed`) and runtime config only; links and comments may name outside hosts; QA's network audit is the gate" |
| S8 | .claude/skills/nltk-tokenization/SKILL.md | add: "Pyodide ships NLTK 3.9.4, build 3.10.4 → parity test for any tokenizer change; per-language Punkt abbreviations; split `¿/¡` and Romance elisions" |
| S9 | .claude/skills/handoff-documentation/SKILL.md | add handoff line "Knowledge/skills now stale: <file> → meta-agent" and "keep the `Knowledge read:` first line in the archived copy" |
| A1 | .claude/agents/mt-engineer.md:47, .claude/agents/pyodide-engineer.md:41 | replace `scripts/fetch_assets.py` with `scripts/fetch_models.py` + `web/scripts/copy-ort.mjs` (MT) and `scripts/fetch_pyodide.py` + `scripts/fetch_nltk_data.py` (PYO), per plan D3 |
| D1 | docs/07-all-netlify-exam-architecture.md (orchestrator) | footnote under the `netlify.toml` sketch: cache headers superseded by plan D7 |
| P-ORC | process (orchestrator) | archive each handoff block in `docs/reviews/`; keep one owner per commit (no WIP checkpoint commits mixing owners when avoidable) |
| Roster | docs/expert-roster.md, docs/agent-brains.md | no change: every lane had an owner and the review pairs caught the majors |

### Open (carried to orchestrator sign-off)
- Live re-check when the hosts are reachable: docs.netlify.com (credits, headers, plugin cache), www.nltk.org (Punkt), onnxruntime.ai (wasmPaths/extern wasm), Kaggle CC0.
- First Netlify deploy is still the proof for build time (< 15 min), deploy size (≈ 747 MB) and the cache plugin.
