---
name: transformersjs-onnx-web
description: "Transformers.js pipeline('translation', ...) with self-hosted ONNX models: env.localModelPath, env.allowRemoteModels=false, env.backends.onnx.wasm.wasmPaths, dtype/quantized models. Use for in-browser translation."
metadata:
  roster-code: D3
  owners: [mt-engineer]
  shared-with: [pyodide-engineer, frontend-engineer]
---

# Transformers.js and ONNX Runtime Web (D3)

**Owner (accountable):** `mt-engineer`
**Shared with (working competence):** `pyodide-engineer`, `frontend-engineer`

- `import { pipeline, env } from "@huggingface/transformers"`.
- `env.allowRemoteModels = false; env.localModelPath = "/models/";` and set `env.backends.onnx.wasm.wasmPaths = "/ort/"` (default is a CDN: must be self-hosted here).
- `const t = await pipeline("translation", "Xenova/opus-mt-en-es"); const [r] = await t(text); r.translation_text`.
- Load per selected pair (lazy); cache in memory; browser Cache API caches files (`env.useBrowserCache`).
- Pin the Transformers.js version in package.json; model file layout must match what that version expects.
- Reference: `knowledge/mt-engineer/03-transformersjs-pipeline.md`, `04-transformersjs-env-self-hosting.md` · https://huggingface.co/docs/transformers.js/custom_usage
