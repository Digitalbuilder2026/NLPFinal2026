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
const MAX_NEW_TOKENS = 256;

/** direction -> Promise<pipeline>; insertion order = LRU order */
const pipes = new Map();

function getPipeline(direction) {
  if (pipes.has(direction)) {
    const p = pipes.get(direction);
    pipes.delete(direction); // refresh LRU position
    pipes.set(direction, p);
    return p;
  }
  const p = pipeline("translation", `Xenova/opus-mt-${direction}`, {
    dtype: "q8", // -> onnx/encoder_model_quantized.onnx + decoder_model_merged_quantized.onnx
    device: "wasm",
    progress_callback: (info) => self.postMessage({ type: "progress", direction, ...info }),
  });
  pipes.set(direction, p);
  p.catch(() => pipes.delete(direction));
  while (pipes.size > MAX_PIPELINES) {
    const [oldKey, old] = pipes.entries().next().value;
    pipes.delete(oldKey);
    old.then((t) => t.dispose?.()).catch(() => {});
  }
  return p;
}

const handlers = {
  async load({ direction }) {
    await getPipeline(direction);
    return { direction, loaded: [...pipes.keys()] };
  },
  async translate({ direction, texts }) {
    const t = await getPipeline(direction);
    const out = [];
    for (const text of texts) {
      if (!text.trim()) {
        out.push("");
        continue;
      }
      const [r] = await t(text, { num_beams: NUM_BEAMS, max_new_tokens: MAX_NEW_TOKENS });
      out.push(r.translation_text);
    }
    return { direction, texts: out };
  },
  async loaded() {
    return { loaded: [...pipes.keys()] };
  },
};

self.addEventListener("message", async (ev) => {
  const { id, type, payload } = ev.data ?? {};
  try {
    if (!handlers[type]) throw new Error(`mt-worker: unknown message type "${type}"`);
    const result = await handlers[type](payload ?? {});
    self.postMessage({ id, ok: true, result });
  } catch (err) {
    self.postMessage({ id, ok: false, error: String(err?.message ?? err) });
  }
});
