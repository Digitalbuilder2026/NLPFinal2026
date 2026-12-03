// Translation API for the UI (owner: mt-engineer). Talks to mt-worker.js; masks entities with entities.js.
// Interface fixed by docs/08-build-plan.md section 2.1. Only same-origin fetches (/models/, /ort/).
import { mask, unmask, findEntities } from "./entities.js";

export const DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"];

let worker = null;
let nextId = 1;
const pending = new Map(); // id -> { resolve, reject }
const progressListeners = new Set();
const loaded = new Set();
const LOAD_STALL_MS = 120_000; // a model load with no progress event for this long is considered stuck

function syncLoaded(list) {
  if (!Array.isArray(list)) return;
  loaded.clear();
  list.forEach((d) => loaded.add(d));
}

/** Reject everything in flight, drop the worker; the next call spawns a fresh one (nothing is loaded in it). */
function resetWorker(err) {
  for (const p of pending.values()) p.reject(err);
  pending.clear();
  worker?.terminate();
  worker = null;
  loaded.clear();
}

function getWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./mt-worker.js", import.meta.url), { type: "module" });
  worker.addEventListener("message", (ev) => {
    const m = ev.data;
    if (m?.type === "progress") {
      for (const fn of progressListeners) fn(m);
      return;
    }
    syncLoaded(m?.ok ? m.result?.loaded : m?.loaded); // worker is the source of truth for what is resident
    const p = pending.get(m?.id);
    if (!p) return;
    pending.delete(m.id);
    m.ok ? p.resolve(m.result) : p.reject(new Error(m.error));
  });
  worker.addEventListener("error", (ev) => resetWorker(new Error(`mt-worker crashed: ${ev.message ?? "unknown error"}`)));
  // A message that cannot be deserialized would otherwise leave its promise pending forever.
  worker.addEventListener("messageerror", () => resetWorker(new Error("mt-worker sent an unreadable message")));
  return worker;
}

function call(type, payload) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    try {
      getWorker().postMessage({ id, type, payload });
    } catch (e) {
      pending.delete(id); // e.g. DataCloneError: do not leak the entry
      reject(e);
    }
  });
}

function checkDirection(direction) {
  if (!DIRECTIONS.includes(direction)) throw new Error(`Unknown direction "${direction}"`);
}

/**
 * Lazy-load one direction. onProgress({status, file, progress, loaded, total, direction}).
 * Rejects (and restarts the worker) if no progress arrives for LOAD_STALL_MS (default 120 s).
 */
export async function preload(direction, onProgress) {
  checkDirection(direction);
  if (loaded.has(direction)) return;
  let timer;
  let rejectStall;
  const stalled = new Promise((_, rej) => { rejectStall = rej; });
  const arm = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const err = new Error(`Loading model ${direction} stalled for ${LOAD_STALL_MS / 1000} s`);
      resetWorker(err); // rejects the pending load call too
      rejectStall(err);
    }, LOAD_STALL_MS);
  };
  const listener = (m) => {
    if (m.direction !== direction) return;
    arm();
    onProgress?.(m);
  };
  progressListeners.add(listener);
  arm();
  try {
    const r = await Promise.race([call("load", { direction }), stalled]);
    syncLoaded(r.loaded);
  } finally {
    clearTimeout(timer);
    progressListeners.delete(listener);
    stalled.catch(() => {}); // avoid an unhandled rejection when the load won the race
  }
}

export function isLoaded(direction) {
  return loaded.has(direction);
}

/**
 * Translate sentence by sentence (sentences come from the NLTK worker).
 * With mask=true and a gazetteer: entities -> XENT{n}X -> translate -> restore; when a placeholder
 * is lost or duplicated, that sentence is translated again unmasked (fallback=true), entities are
 * still returned for highlighting.
 * `sentences[i].source` is the NFC-normalized input; entity start/end offsets refer to that string (not the
 * raw input), so highlight against `source`.
 * @returns {Promise<{text:string, sentences:{source,masked,output,entities:any[],fallback:boolean}[], ms:number}>}
 */
export async function translateSentences(sentences, direction, { mask: doMask = true, gazetteer = null, onProgress } = {}) {
  checkDirection(direction);
  const t0 = performance.now();
  if (!isLoaded(direction)) await preload(direction, onProgress);

  const prepared = sentences.map((s) => {
    const source = s.normalize("NFC");
    if (doMask && gazetteer) {
      const { masked, mapping } = mask(source, gazetteer);
      return { source, masked, mapping, entities: findEntities(source, gazetteer) };
    }
    return { source, masked: source, mapping: [], entities: gazetteer ? findEntities(source, gazetteer) : [] };
  });

  const { texts } = await call("translate", { direction, texts: prepared.map((p) => p.masked) });
  const results = prepared.map((p, i) => {
    let output = texts[i];
    let fallback = false;
    if (p.mapping.length) {
      const r = unmask(output, p.mapping);
      if (r.ok) output = r.text;
      else fallback = true;
    }
    return { source: p.source, masked: p.masked, output, entities: p.entities, fallback };
  });

  const redo = results.map((r, i) => (r.fallback ? i : -1)).filter((i) => i >= 0);
  if (redo.length) {
    const { texts: plain } = await call("translate", { direction, texts: redo.map((i) => results[i].source) });
    redo.forEach((i, k) => { results[i].output = plain[k]; });
  }
  return { text: results.map((r) => r.output).join(" "), sentences: results, ms: Math.round(performance.now() - t0) };
}
