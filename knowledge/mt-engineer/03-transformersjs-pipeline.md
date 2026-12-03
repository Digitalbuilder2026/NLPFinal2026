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
