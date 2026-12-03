# Transformers.js env: local models only, self-hosted WASM

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/transformers.js/custom_usage
- https://huggingface.co/docs/transformers.js/api/env

```js
import { env } from "@huggingface/transformers";
env.allowRemoteModels = false;           // never call huggingface.co
env.allowLocalModels = true;             // default is false in browsers
env.localModelPath = "/models/";         // -> /models/Xenova/opus-mt-en-es/...
env.useBrowserCache = true;              // Cache API for model files
env.backends.onnx.wasm.wasmPaths = "/ort/";   // default points at a CDN (jsDelivr)!
```
- Custom usage docs: to use local models, set `localModelPath` and disable remote models; files must follow the same layout as the Hub repo (`config.json`, `tokenizer.json`, `onnx/...`).
- **Hidden CDN:** ONNX Runtime Web loads its `.wasm`/`.mjs` files from a CDN unless `wasmPaths` is set. Copy them from `node_modules/onnxruntime-web/dist/` (exact files depend on the version) to `web/public/ort/` in the build.
- `/ort/*.wasm` must be served as `application/wasm` (Netlify does this by extension). Add long cache headers.
- QA's network audit verifies that no request leaves the site origin.
