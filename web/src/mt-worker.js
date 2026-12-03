// Module worker: Transformers.js OPUS-MT translation from self-hosted files (owner: mt-engineer).
// Protocol (web-workers-messaging skill): request {id, type, payload} -> reply {id, ok, result|error};
// progress events are {type:"progress", direction, ...fileProgress} (no id).
//
// Docs: https://huggingface.co/docs/transformers.js/api/env
//       https://huggingface.co/docs/transformers.js/custom_usage
//       https://huggingface.co/docs/transformers.js/guides/dtypes
//       https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html
import { pipeline, env } from "@huggingface/transformers";

// --- Local-only configuration: the live site never talks to huggingface.co or a CDN. -------------
env.allowRemoteModels = false;
env.allowLocalModels = true;
env.localModelPath = "/models/"; // -> /models/Xenova/opus-mt-en-es/{config.json,tokenizer.json,onnx/...}
env.useBrowserCache = true; // Cache API keeps the ~110 MB per pair after the first load
// Transformers.js 4.x defaults to a jsDelivr URL for ONNX Runtime Web; point it at our own copy.
// Files are produced by web/scripts/copy-ort.mjs (npm prebuild). Object form = explicit file names
// (matches what Transformers.js itself would pick: ".asyncify" build, see copy-ort.mjs).
env.backends.onnx.wasm.wasmPaths = {
  mjs: "/ort/ort-wasm-simd-threaded.asyncify.mjs",
  wasm: "/ort/ort-wasm-simd-threaded.asyncify.wasm",
};
// No COOP/COEP headers are planned, so SharedArrayBuffer is unavailable: ORT would fall back to 1
// thread anyway. Say it explicitly so no worker-pool/blob URL is attempted.
env.backends.onnx.wasm.numThreads = 1;

const MAX_PIPELINES = 2; // each loaded pair holds ~110 MB of weights in memory
const NUM_BEAMS = 4; // same as the build-time Python setting and generation_config.json
const NUM_BEAMS_LONG = 2; // beam fallback for long inputs (see LONG_INPUT_CHARS, measured in knowledge note)
const LONG_INPUT_CHARS = 160; // sentences longer than this use NUM_BEAMS_LONG
const MAX_NEW_TOKENS = 256;

/** direction -> pipeline (only fully loaded ones); insertion order = LRU order */
const pipes = new Map();
const loadedList = () => [...pipes.keys()];

/**
 * Messages are processed strictly one at a time (promise chain, see bottom of file), so a pipeline can
 * never be disposed while a translate call is running on it, and loads/evictions never overlap.
 * Eviction happens BEFORE loading a new pair, so at most MAX_PIPELINES sets of weights are resident.
 */
async function getPipeline(direction) {
  const hit = pipes.get(direction);
  if (hit) {
    pipes.delete(direction); // refresh LRU position
    pipes.set(direction, hit);
    return hit;
  }
  while (pipes.size >= MAX_PIPELINES) {
    const [oldKey, old] = pipes.entries().next().value;
    pipes.delete(oldKey);
    try { await old.dispose?.(); } catch { /* best effort */ }
  }
  const t = await pipeline("translation", `Xenova/opus-mt-${direction}`, {
    dtype: "q8", // -> onnx/encoder_model_quantized.onnx + decoder_model_merged_quantized.onnx
    device: "wasm",
    progress_callback: (info) => self.postMessage({ type: "progress", direction, ...info }),
  });
  pipes.set(direction, t);
  return t;
}

const handlers = {
  async load({ direction }) {
    await getPipeline(direction);
    return { direction, loaded: loadedList() };
  },
  async translate({ direction, texts }) {
    const t = await getPipeline(direction);
    const out = [];
    for (const text of texts) {
      if (!text.trim()) {
        out.push("");
        continue;
      }
      const num_beams = text.length > LONG_INPUT_CHARS ? NUM_BEAMS_LONG : NUM_BEAMS;
      const [r] = await t(text, { num_beams, max_new_tokens: MAX_NEW_TOKENS });
      out.push(r.translation_text);
    }
    return { direction, texts: out, loaded: loadedList() };
  },
  async loaded() {
    return { loaded: loadedList() };
  },
};

let queue = Promise.resolve(); // serializes all requests
self.addEventListener("message", (ev) => {
  const { id, type, payload } = ev.data ?? {};
  queue = queue.then(async () => {
    try {
      if (!handlers[type]) throw new Error(`mt-worker: unknown message type "${type}"`);
      const result = await handlers[type](payload ?? {});
      self.postMessage({ id, ok: true, result });
    } catch (err) {
      self.postMessage({ id, ok: false, error: String(err?.message ?? err), loaded: loadedList() });
    }
  });
});
