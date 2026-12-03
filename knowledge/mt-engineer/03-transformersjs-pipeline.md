# Transformers.js translation pipeline

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/transformers.js/index
- https://huggingface.co/docs/transformers.js/api/pipelines
- https://huggingface.co/docs/transformers.js/pipelines

```js
import { pipeline } from "@huggingface/transformers";
const translator = await pipeline("translation", "Xenova/opus-mt-en-es", {
  dtype: "q8",                         // which ONNX precision to load (must exist on our site)
  progress_callback: (p) => postMessage({ type: "progress", ...p }),
});
const [out] = await translator("Where is the train station?");
out.translation_text;
```
- `pipeline(task, model, options)` returns an async callable. Translation output: `[{ translation_text }]`.
- `src_lang` / `tgt_lang` options are for multilingual models (NLLB, M2M100). Not needed for OPUS-MT pairs.
- Generation options can be passed at call time (e.g. `max_new_tokens`, `num_beams`). Keep greedy/beam small for speed.
- Run it inside a Web Worker so the UI thread stays responsive. One pipeline instance per direction, created lazily and cached in a Map.
- `progress_callback` reports file download progress (status `initiate`/`progress`/`done`/`ready`) — use it for the loading bar.
- Pin the package version; option names (`dtype`, older `quantized`) differ between v2 (`@xenova/transformers`) and v3+ (`@huggingface/transformers`).

## Warm-translation timing (measured 2026-12-03, W2b; `node web/scripts/bench-mt.mjs`)
Node 22, onnxruntime-node (multi-thread CPU, 4 shared cores, other agents running, so noisy), same q8 files as the browser, median of 3 warm runs. Browser WASM with 1 thread is expected to be roughly 2-4x slower (not measured here; needs a Playwright run, QA).
- Short sentence (~45-55 chars): 0.2-1.1 s for all six directions, any beam count.
- Long sentence (~260-290 chars, ~60 tokens): beams 4 = en-es 3.3 s, es-en 1.5, en-it 4.7, it-en 4.5, en-fr 1.5, fr-en 2.9 s. Beams 2 / 1 gave only 0-30% gain and was within noise for most pairs (en-it, it-en not faster).
- Decision: keep beams 4 for sentences <= 160 chars, beams 2 above (mt-worker.js `LONG_INPUT_CHARS`). Real lever for the budget is NLTK sentence splitting (one sentence per call), not the beam count. If browser measurements show > 3 s on typical 60-char sentences, drop NUM_BEAMS to 2 globally.
