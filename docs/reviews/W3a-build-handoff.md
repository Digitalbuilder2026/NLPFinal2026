# W3a handoff (netlify-build-engineer) — full local build proof
Result: PASS, exit 0 on both runs (HF_TOKEN unset → Tatoeba skipped by design). Caches (.cache/huggingface ~2.6 GB, pyodide, pip, nltk) were warm, so download time is excluded.

| step | run 1 (--fresh) s | run 2 s |
|---|---|---|
| fetch_nltk_data | 1 | 0 |
| sample_reviews | 9 | 1 |
| fetch_tatoeba | 0 (skipped) | 0 |
| build_nlp | 40 | 0 |
| translate_phrasebook | 1 (MT cache) | 0 |
| build_lemmas | 12 | 12 (no skip) |
| evaluate | 6 (MT cache) | 7 (no skip) |
| fetch_models (bg) | 36 | 0 |
| fetch_pyodide (bg) | 44 | 0 |
| contract_tests | 1 (66 passed) | 1 |
| npm_ci | 16 | 20 |
| vite_build | 1 | 2 |
| total | 91 | 47 |

Cold single-step timings from W2: translate_phrasebook 291 s, evaluate 243 s (no MT cache). Netlify estimate: 3–5 min with caches; first cold build ≈ 11 min compute + 1–3 min downloads (under 15 min limit).
web/dist 747 MB: models 705 MB (12 q8 ONNX, largest 68.1 MB it-en decoder), ort 26 MB (one wasm), pyodide 15 MB, data 1.2 MB, assets 604 KB, nltk_data 604 KB. Per pair 113–137 MB.
Done-test paths all present. build_nlp verified deterministic (sha256 equal across two --force runs, generated_at stripped; 94 SVGs identical).
Open: build_lemmas and evaluate never skip (stamp needed); npm ci uncached; Netlify cache plugin unverified until first real deploy.
