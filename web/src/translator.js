// Translation API for the UI (owner: mt-engineer). Talks to mt-worker.js; masks entities with entities.js.
// Interface fixed by docs/08-build-plan.md section 2.1. Only same-origin fetches (/models/, /ort/).
import { mask, unmask, findEntities } from "./entities.js";

export const DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"];

let worker = null;
let nextId = 1;
const pending = new Map();
const progressListeners = new Set();
const loaded = new Set();

function getWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./mt-worker.js", import.meta.url), { type: "module" });
  worker.addEventListener("message", (ev) => {
    const m = ev.data;
    if (m?.type === "progress") {
      for (const fn of progressListeners) fn(m);
      return;
    }
    const p = pending.get(m?.id);
    if (!p) return;
    pending.delete(m.id);
    m.ok ? p.resolve(m.result) : p.reject(new Error(m.error));
  });
  worker.addEventListener("error", (ev) => {
    const err = new Error(`mt-worker crashed: ${ev.message ?? "unknown error"}`);
    for (const p of pending.values()) p.reject(err);
    pending.clear();
    worker = null; // next call spawns a fresh worker
    loaded.clear();
  });
  return worker;
}

function call(type, payload) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    getWorker().postMessage({ id, type, payload });
  });
}

function checkDirection(direction) {
  if (!DIRECTIONS.includes(direction)) throw new Error(`Unknown direction "${direction}"`);
}

/** Lazy-load one direction. onProgress({status, file, progress, loaded, total, direction}). */
export async function preload(direction, onProgress) {
  checkDirection(direction);
  if (loaded.has(direction)) return;
  const listener = onProgress ? (m) => m.direction === direction && onProgress(m) : null;
  if (listener) progressListeners.add(listener);
  try {
    const r = await call("load", { direction });
    loaded.clear(); // worker keeps at most 2 pipelines; mirror its answer
    r.loaded.forEach((d) => loaded.add(d));
  } finally {
    if (listener) progressListeners.delete(listener);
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
