// Vite config. Docs: https://vite.dev/config/
import { defineConfig, defaultClientConditions } from "vite";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  root,
  publicDir: "public", // served at / unhashed; build outputs (data, models, pyodide, nltk_data, ort) live here
  build: { outDir: "dist", target: "es2022", emptyOutDir: true },
  worker: { format: "es" },
  // onnxruntime-web ships a build that does NOT embed its .wasm URL ("extern wasm"); with it Vite does
  // not emit a duplicate 27 MB hashed copy into dist/assets. The runtime loads /ort/*.wasm instead
  // (env.backends.onnx.wasm.wasmPaths in mt-worker.js, files copied by scripts/copy-ort.mjs).
  // Docs: https://onnxruntime.ai/docs/tutorials/web/build-web-app.html , https://vite.dev/config/shared-options#resolve-conditions
  resolve: { conditions: [...defaultClientConditions, "onnxruntime-web-use-extern-wasm"] },
  optimizeDeps: { exclude: ["@huggingface/transformers"] },
  server: { host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
