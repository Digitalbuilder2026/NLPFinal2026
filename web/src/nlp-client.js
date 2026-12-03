// Main-thread client for the NLTK/Pyodide worker (owner: pyodide-engineer).
// Interface fixed by docs/08-build-plan.md section 2.1. One lazily created module worker, promise per request id.
// Docs: https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker
//       https://vite.dev/guide/features#web-workers

let worker = null;
let nextId = 1;
const pending = new Map(); // id -> { resolve, reject, onProgress }
let initPromise = null;
let ready = false;

function getWorker() {
  if (!worker) {
    worker = new Worker(new URL("./nlp-worker.js", import.meta.url), { type: "module" });
    worker.onmessage = ({ data }) => {
      const p = pending.get(data.id);
      if (!p) return;
      if (data.progress) { p.onProgress?.(data.progress); return; }
      pending.delete(data.id);
      if (data.ok) p.resolve(data.result);
      else p.reject(new Error(data.error));
    };
    worker.onerror = (ev) => {
      const err = new Error(ev.message || "NLP worker crashed");
      for (const p of pending.values()) p.reject(err);
      pending.clear();
      worker.terminate();
      worker = null; initPromise = null; ready = false; // next call starts a fresh worker
    };
  }
  return worker;
}

function call(type, payload, onProgress) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject, onProgress });
    getWorker().postMessage({ id, type, payload });
  });
}

/** Start (once) loading Pyodide + NLTK. onProgress({stage: "pyodide"|"nltk"|"data"|"ready", pct}). Idempotent. */
export function initNlp({ onProgress } = {}) {
  if (!initPromise) {
    initPromise = call("init", {}, onProgress).then(
      (r) => { ready = true; return r; },
      (e) => { initPromise = null; throw e; },
    );
  }
  return initPromise.then(() => undefined);
}

export function isNlpReady() { return ready; }

/** -> {lang, sentences:[{text, tokens:[{text,is_stop,is_alpha}]}], vader: {neg,neu,pos,compound}|null} */
export function analyze(text, lang) { return call("analyze", { text, lang }); }

/** English-only VADER -> {neg,neu,pos,compound} */
export function vader(text) { return call("vader", { text }); }
