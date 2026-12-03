# R3 — pyodide-engineer reviews nlp_runtime.py (nltk-expert) + MT browser code (mt-engineer)
Verdict: **approve with fixes**. Smoke 4.3 s OK; parity tests pass; ORT files byte-identical to installed onnxruntime-web; no hashed wasm in dist/assets. Object-form `wasmPaths` and `onnxruntime-web-use-extern-wasm` condition judged correct.

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | tests/test_static_compliance.py:79 | regex expects `wasmPaths = "/ort/"`; code uses object form | accept object form | QA |
| 2 | major | tests/test_static_compliance.py:88 | expects literal `indexURL: "/pyodide/"` | match real constant | QA |
| 3 | minor | tests/test_static_compliance.py:44 | flags huggingface.co in comments/credit text | strip comments / allow docs links | QA |
| 4 | major | web/src/mt-worker.js:46-50,61-74 | LRU eviction can dispose a pipeline mid-translation (concurrent messages) | serialize messages or refcount; never evict active | MT |
| 5 | minor | mt-worker.js:48-50 | 3 pipelines resident during eviction (~330 MB) | dispose before new load | MT |
| 6 | minor | mt-worker.js:65 | num_beams 4 on 1-thread wasm may exceed 3 s budget | measure; fallback beams 2 for long input | MT |
| 7 | minor | mt-worker.js:19-24, copy-ort.mjs:36 | asyncify names hardcoded; no build check | fail build if suffix differs or write manifest | MT |
| 8 | minor | netlify.toml CSP | Transformers.js imports wasm factory from blob: — script-src lacks blob: | add blob: before enforcing CSP | BUILD |
| 9 | minor | web/src/translator.js:27-41 | no onmessageerror / load timeout; pending leak on postMessage throw | mirror nlp-client (≈120 s timeout) | MT |
| 10 | minor | translator.js:56-60 | `loaded` mirror can be stale after eviction | worker pushes loaded set | MT |
| 11 | minor | web/src/py/nlp_runtime.py:66,88 | vader() skips _prep | use _prep or document | NLTK |
| 12 | minor | web/package.json | onnxruntime-web pinned only transitively | keep lockfile + npm ci | BUILD |
