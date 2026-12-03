# R7 — qa-engineer reviews frontend-engineer W1
Verdict: **approve with fixes**. Fixture build: 14/14 Playwright specs pass, 0 off-origin requests; all 36 test ids present; 360 px OK; no console errors.

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | web/scripts/copy-fixtures.mjs:15-24 | overwrite guard checks only insights.json; missing/unreadable insights or missing corpus.revision → overwrites real gazetteer/eval/lemmas | check every target; skip any non-synthetic file; never write unless all targets provably fixtures | FE |
| 2 | minor | web/src/pages/insights.js:10-12 | h1 → h3 heading jump | h2 for sections | FE |
| 3 | minor | insights.js ~162 | whole city div aria-live + announce() → double/verbose SR output | drop aria-live on body | FE |
| 4 | minor | pages/phrasebook.js ~70 | result count role=status + announce() → spoken twice | use one | FE |
| 5 | minor | insights.js renderCity 20-90 | no optional chaining; partial real data throws | `?.`/`?? []` + per-section empty state | FE |
| 6 | minor | pages/resources.js ~8 | `#res-N` jump links clash with hash router → redirect to translate | buttons that scroll, or router ignores unknown hashes | FE |
| 7 | minor | data.js / pages/translate.js | missing MT assets → "Unexpected token '<'" shown to user | friendly "model files missing" message | FE |
| 8 | minor | web build | Vite copies 26.8 MB ort wasm into dist/assets (duplicate of /ort/) | exclude from bundle; verify /ort/ is what loads | MT |
| 9 | info | translate.js | idle warm-up downloads Pyodide + EN→ES model on page open | none (allowed) | — |
