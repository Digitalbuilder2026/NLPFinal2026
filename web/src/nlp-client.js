// Main-thread client for the NLTK/Pyodide worker (owner: pyodide-engineer).
// Interface fixed by docs/08-build-plan.md section 2.1. One lazily created module worker, promise per request id.
// Docs: https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker
//       https://vite.dev/guide/features#web-workers

let worker = null;
let nextId = 1;
const pending = new Map(); // id -> { resolve, reject, onProgress }
let initPromise = null;
let ready = false;
const INIT_TIMEOUT_MS = 60_000; // Pyodide + NLTK should be ready in < 10 s (budget); 60 s means something is stuck

function resetWorker(err) {
  for (const p of pending.values()) p.reject(err);
  pending.clear();
  worker?.terminate();
  worker = null; initPromise = null; ready = false; // next call starts a fresh worker
}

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
      resetWorker(new Error(ev.message || "NLP worker crashed"));
    };
    // A message that cannot be deserialized would otherwise leave its promise pending forever.
    worker.onmessageerror = () => resetWorker(new Error("NLP worker sent an unreadable message"));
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
    let timer;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => {
        const err = new Error(`NLP init timed out after ${INIT_TIMEOUT_MS / 1000} s`);
        resetWorker(err); // rejects the pending init call too and lets a later initNlp() retry on a fresh worker
        reject(err);
      }, INIT_TIMEOUT_MS);
    });
    initPromise = Promise.race([call("init", {}, onProgress), timeout]).then(
      (r) => { ready = true; return r; },
      (e) => { initPromise = null; throw e; },
    ).finally(() => clearTimeout(timer));
  }
  return initPromise.then(() => undefined);
}

export function isNlpReady() { return ready; }

/** -> {lang, sentences:[{text, tokens:[{text,is_stop,is_alpha}]}], vader: {neg,neu,pos,compound}|null} */
export function analyze(text, lang) { return call("analyze", { text, lang }); }

/** English-only VADER -> {neg,neu,pos,compound} */
export function vader(text) { return call("vader", { text }); }
