# Browser performance budget and measurement

**Sources (official docs, retrieved Dec 2026):**
- https://developer.mozilla.org/en-US/docs/Web/API/Performance/mark
- https://web.dev/articles/lcp
- docs/07-all-netlify-exam-architecture.md (Risks)

| Stage | Budget (typical laptop, warm network) |
|---|---|
| Page interactive | < 2 s |
| Pyodide + NLTK + data ready | < 10 s (cold), < 3 s (HTTP-cached) |
| First translation for a pair (model download + init) | < 15 s |
| Warm translation of 1–2 sentences | < 3 s |
- Measure with `performance.mark("pyodide-start")` / `performance.measure(...)`; log them in dev mode and report them in the evaluation.
- Start loading the NLTK worker and the default pair (EN→ES) after first paint (`requestIdleCallback`).
- Show progress for every slow stage; never block input.
- Memory: each OPUS-MT quantized model uses tens of MB of RAM; drop pipelines not used for a while if memory grows.
