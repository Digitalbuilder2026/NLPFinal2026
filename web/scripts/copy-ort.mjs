// npm "prebuild": copy the ONNX Runtime Web WASM runtime that @huggingface/transformers uses into
// web/public/ort/ so the site never loads it from a CDN (Transformers.js 4.x defaults to jsDelivr).
// Owner: mt-engineer.
// Docs: https://huggingface.co/docs/transformers.js/api/env (env.backends.onnx.wasm.wasmPaths)
//       https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html (wasmPaths)
//
// transformers.web.js imports "onnxruntime-web/webgpu" and, unless wasmPaths is set, points ORT at
//   <cdn>/ort-wasm-simd-threaded.asyncify.{mjs,wasm}
// (".asyncify" suffix, except Safari < 26 without WebGPU, which would use the unsuffixed build).
// mt-worker.js sets wasmPaths to /ort/ort-wasm-simd-threaded.asyncify.{mjs,wasm}.
import { createRequire } from "node:module";
import { existsSync, mkdirSync, copyFileSync, readFileSync, statSync, readdirSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const webDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outDir = join(webDir, "public", "ort");
const require = createRequire(join(webDir, "package.json"));

// Resolve onnxruntime-web the way @huggingface/transformers would (it may be nested or hoisted).
const tjsEntry = require.resolve("@huggingface/transformers");
const tjsRequire = createRequire(tjsEntry);
let ortDist = null;
try {
  let dir = dirname(tjsRequire.resolve("onnxruntime-web/webgpu"));
  while (dir !== dirname(dir) && !existsSync(join(dir, "package.json"))) dir = dirname(dir);
  const pkg = JSON.parse(readFileSync(join(dir, "package.json"), "utf-8"));
  if (pkg.name === "onnxruntime-web") ortDist = { root: dir, version: pkg.version };
} catch { /* fall through */ }
if (!ortDist) {
  console.error("copy-ort: cannot resolve onnxruntime-web from @huggingface/transformers. Run `npm ci` in web/.");
  process.exit(1);
}

// Files the installed Transformers.js default would fetch from the CDN (checked against its source).
const tjsSource = readFileSync(join(dirname(dirname(tjsEntry)), "dist", "transformers.web.js"), "utf-8");
const m = tjsSource.match(/let wasmPathSuffix = "([^"]*)"/);
// mt-worker.js hardcodes the ".asyncify" file names. If a Transformers.js upgrade changes the default
// build, fail loudly instead of shipping files the worker never requests (review R3 #7).
const EXPECTED_SUFFIX = ".asyncify";
if (!m || m[1] !== EXPECTED_SUFFIX) {
  console.error(`copy-ort: Transformers.js default wasm suffix is ${m ? JSON.stringify(m[1]) : "not found"}, ` +
    `but src/mt-worker.js expects "${EXPECTED_SUFFIX}". Update wasmPaths in mt-worker.js and EXPECTED_SUFFIX here together.`);
  process.exit(1);
}
const suffix = m[1];
const base = `ort-wasm-simd-threaded${suffix}`;
const wanted = [`${base}.mjs`, `${base}.wasm`];

// Start from a clean directory so stale files from another version never ship.
if (existsSync(outDir)) for (const f of readdirSync(outDir)) rmSync(join(outDir, f), { force: true });
mkdirSync(outDir, { recursive: true });

let total = 0;
for (const name of wanted) {
  const src = join(ortDist.root, "dist", name);
  if (!existsSync(src)) {
    console.error(`copy-ort: ${src} not found (onnxruntime-web ${ortDist.version}). Aborting.`);
    process.exit(1);
  }
  copyFileSync(src, join(outDir, name));
  const size = statSync(src).size;
  total += size;
  console.log(`copy-ort: ${name}  ${(size / 1e6).toFixed(1)} MB`);
}
console.log(`copy-ort: onnxruntime-web ${ortDist.version} -> web/public/ort/ (${(total / 1e6).toFixed(1)} MB total)`);
