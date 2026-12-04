# Transformers.js env: local models only, self-hosted WASM

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/transformers.js/custom_usage
- https://huggingface.co/docs/transformers.js/api/env (re-checked live 2026-12-04 by meta-agent W4)
- Installed packages (verified 2026-12-04): `@huggingface/transformers` 4.3.2 (`web/node_modules/@huggingface/transformers/dist/transformers.web.js`), `onnxruntime-web` 1.31.0-dev.20260914-8d85527a0 (`web/node_modules/onnxruntime-web/package.json`). onnxruntime.ai docs were unreachable from the container, so the ORT facts below are verified against the installed package, not the live ORT docs.

```js
// web/src/mt-worker.js (as shipped)
import { env } from "@huggingface/transformers";
env.allowRemoteModels = false;           // never call huggingface.co (default true)
env.allowLocalModels = true;             // default is false in browsers
env.localModelPath = "/models/";         // -> /models/Xenova/opus-mt-en-es/...
env.useBrowserCache = true;              // Cache API for model files (default true if available)
env.backends.onnx.wasm.wasmPaths = {     // object form {mjs, wasm}; every path under /ort/
  mjs:  "/ort/ort-wasm-simd-threaded.asyncify.mjs",
  wasm: "/ort/ort-wasm-simd-threaded.asyncify.wasm",
};
// pipeline("translation", "Xenova/opus-mt-en-es", { dtype: "q8" })
//   -> onnx/encoder_model_quantized.onnx + onnx/decoder_model_merged_quantized.onnx
```
- Custom usage docs: to use local models, set `localModelPath` and disable remote models; files must follow the same layout as the Hub repo (`config.json`, `tokenizer.json`, `onnx/...`).
- **Hidden CDN (verified in 4.3.2 source):** if `wasmPaths` is unset, Transformers.js sets it to the **object** `{mjs, wasm}` pointing at `https://cdn.jsdelivr.net/npm/onnxruntime-web@<ver>/dist/ort-wasm-simd-threaded.asyncify.{mjs,wasm}` (suffix `.asyncify`; unsuffixed only on Safari < 26 without WebGPU). So we must set it ourselves, and the self-hosted files are the **`.asyncify`** pair, not the plain `ort-wasm-simd-threaded.*` files older notes mention.
- `web/scripts/copy-ort.mjs` (npm `prebuild`) copies exactly that pair from the `onnxruntime-web` that Transformers.js resolves into `web/public/ort/` (~27 MB), and **fails the build** if the `wasmPathSuffix` in `transformers.web.js` stops being `.asyncify` (R3 #7). Upgrade Transformers.js → rerun prebuild and check that guard.
- **Why the object form:** with `env.useWasmCache` (default true when the Cache API exists) and an object `wasmPaths`, Transformers.js pre-fetches both files, caches them, and swaps `wasmPaths.mjs` for a **`blob:` URL** of the factory. Consequence: the CSP needs `script-src 'self' blob:` (netlify.toml, R3 #8). A string `"/ort/"` also stays same-origin but skips that cache path. Plan §2 rule 8 allows either (amended after R8).
- **No duplicate wasm in `dist/assets`:** `onnxruntime-web` exports an `onnxruntime-web-use-extern-wasm` resolve condition (e.g. `./webgpu` → `dist/ort.webgpu.min.mjs` instead of the default `ort.webgpu.bundle.min.mjs`, which bundles the wasm as an asset). `web/vite.config.js` adds it via `resolve.conditions: [...defaultClientConditions, "onnxruntime-web-use-extern-wasm"]`, so Vite no longer emits a hashed 27 MB copy (R7 #8). Verified in `onnxruntime-web/package.json` "exports".
- `/ort/*.wasm` must be served as `application/wasm`; `.mjs` as JavaScript (both set in `netlify.toml`). Cache header for `/ort/*` is `public, max-age=604800, must-revalidate` (unversioned path; see plan D7), not `immutable`.
- QA's network audit verifies that no request leaves the site origin (W3b: 64 requests, 0 off-origin).
