# R8 — meta-agent compliance review of the whole tree
Verdict: **approve with fixes**. Shipped code follows doc 07 (no functions, same-origin fetches only, allowRemoteModels=false, self-hosted Pyodide/ORT/nltk_data, HF_TOKEN build-only, downloads pinned). Ruling: change the static-compliance test, not the code; object-form wasmPaths is allowed (plan §2 rule 8 amended).

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | tests/test_static_compliance.py:36-44 | any forbidden-host mention fails, incl. credit links and doc comments | strip JS comments; exempt user-facing link files; network audit is the gate | QA |
| 2 | major | tests/test_static_compliance.py:79 | regex rejects object-form wasmPaths | accept string or object, all paths `/ort/`, no `://` | QA |
| 3 | major | tests/test_static_compliance.py:50-58 | `<a>` exemption never matches → footer GitHub link fails | only check loading tags (script/link/img/iframe/source/embed) | QA |
| 4 | minor | tests/test_static_compliance.py:14,40 | exemption by bare filename `resources.js` | repo-relative paths | QA |
| 5 | major | netlify.toml:43-62 | `immutable` 1-year cache on unversioned /pyodide/, /ort/, /nltk_data/, /models/ | `max-age=604800, must-revalidate`; immutable only /assets/* (orchestrator decision) | BUILD |
| 6 | risk | fetch_models / copy-ort | deploy ≈ 780 MB; files ≫ 10 MB | early real Netlify deploy; fallback fewer pairs | BUILD/ORC |
| 7 | risk | README | Free plan 300 credits/mo; 20 credits/GB; 15/prod deploy → ≈20 full sessions/mo | state budget in README; use deploy previews | BUILD |
| 8 | minor | fetch_tatoeba.py:89 | no revision pin | pin sha (also R1 #7) | DATA |
| 9 | minor | netlify_build.sh / build-cache plugin | .cache/pip likely useless (auto install runs before plugin) | check first build log | BUILD |
| 10–11 | pass | — | runtime/self-hosting/gitignore/secret checks pass | — | — |
