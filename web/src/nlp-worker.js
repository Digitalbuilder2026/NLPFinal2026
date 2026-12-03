// Module Web Worker: self-hosted Pyodide + NLTK (owner: pyodide-engineer).
// Everything is fetched from our own origin: /pyodide/ (runtime + nltk wheels) and /nltk_data/nltk_data.zip.
// No CDN, no nltk.download(), no micropip.install() at runtime.
//
// Protocol (main thread <-> worker), see nlp-client.js:
//   in : { id, type: "init" | "analyze" | "vader", payload }
//   out: { id, ok: true, result } | { id, ok: false, error }       (final reply, exactly one per request)
//        { id, progress: { stage: "pyodide"|"nltk"|"data"|"ready", pct } }  (zero or more, init only)
// Docs: https://pyodide.org/en/stable/usage/webworker.html
//       https://pyodide.org/en/stable/usage/loading-packages.html
//       https://pyodide.org/en/stable/usage/api/js-api.html#pyodide.unpackArchive

const PYODIDE_INDEX = "/pyodide/";
const NLTK_DATA_DIR = "/nltk_data";
const NLTK_DATA_ZIP = "/nltk_data/nltk_data.zip";

// nlp_runtime.py (owned by nltk-expert) is bundled as a string. A static ?raw import: if the file is ever missing,
// the Vite build fails loudly instead of the app failing at runtime. https://vite.dev/guide/assets#importing-asset-as-string
import RUNTIME_PY from "./py/nlp_runtime.py?raw";

let readyPromise = null; // started lazily by the first message
let py = null;
let fns = null; // { analyze, vader } PyProxies, kept for the worker lifetime
const timings = {};
// Every caller that waits on init gets progress, not only the first one (fan-out + replay of the last event).
const reporters = new Set();
let lastProgress = null;
function broadcast(p) {
  lastProgress = p;
  for (const r of reporters) r(p);
}

function mark(name) {
  timings[name] = Math.round(performance.now());
  try { performance.mark(`nlp:${name}`); } catch { /* not fatal */ }
}

function startInit(report) {
  if (report) {
    reporters.add(report);
    if (lastProgress) report(lastProgress);
  }
  if (!readyPromise) {
    const report = broadcast;
    readyPromise = (async () => {
      mark("start");
      report({ stage: "pyodide", pct: 0 });
      // Dynamic import of a file from public/ (not bundled by Vite): https://vite.dev/guide/assets#the-public-directory
      const { loadPyodide } = await import(/* @vite-ignore */ new URL(`${PYODIDE_INDEX}pyodide.mjs`, self.location.origin).href);
      py = await loadPyodide({ indexURL: PYODIDE_INDEX });
      mark("pyodide");
      report({ stage: "nltk", pct: 35 });
      await py.loadPackage("nltk"); // wheels come from /pyodide/ via pyodide-lock.json
      mark("nltk-wheels");

      report({ stage: "data", pct: 55 });
      const res = await fetch(NLTK_DATA_ZIP);
      if (!res.ok) throw new Error(`GET ${NLTK_DATA_ZIP} -> ${res.status}`);
      const buf = await res.arrayBuffer();
      py.FS.mkdirTree(NLTK_DATA_DIR);
      py.unpackArchive(buf, "zip", { extractDir: NLTK_DATA_DIR });
      mark("nltk-data");

      report({ stage: "data", pct: 80 });
      py.runPython(RUNTIME_PY);
      const setup = py.globals.get("setup");
      try { setup(NLTK_DATA_DIR).destroy?.(); } finally { setup.destroy(); }
      fns = { analyze: py.globals.get("analyze_json"), vader: py.globals.get("vader_json") }; // JSON strings: no PyProxy conversion
      mark("runtime");
      report({ stage: "ready", pct: 100 });
      return { timings: { ...timings }, pyodide: py.version };
    })().catch((e) => { readyPromise = null; lastProgress = null; throw e; }); // allow a retry after a failure
  }
  return readyPromise.finally(() => reporters.delete(report));
}

// nlp_runtime.py returns JSON strings (str -> JS string automatically); parse them. If a PyProxy ever comes back,
// convert with toJs and destroy it.
function toPlain(v) {
  if (typeof v === "string") return JSON.parse(v);
  if (v == null || typeof v.toJs !== "function") return v;
  try { return v.toJs({ dict_converter: Object.fromEntries }); } finally { v.destroy(); }
}

const handlers = {
  init: async (_payload, report) => startInit(report),
  analyze: async ({ text, lang }, report) => {
    await startInit(report);
    return toPlain(fns.analyze(String(text ?? ""), String(lang ?? "en"))); // text passed as an argument, never spliced into code
  },
  vader: async ({ text }, report) => {
    await startInit(report);
    return toPlain(fns.vader(String(text ?? "")));
  },
};

self.onmessage = async ({ data }) => {
  const { id, type, payload } = data || {};
  const report = (p) => self.postMessage({ id, progress: p });
  try {
    const h = handlers[type];
    if (!h) throw new Error(`unknown message type: ${type}`);
    self.postMessage({ id, ok: true, result: await h(payload || {}, report) });
  } catch (e) {
    self.postMessage({ id, ok: false, error: String(e?.message || e) });
  }
};
