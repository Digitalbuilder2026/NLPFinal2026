import { h } from "./dom.js";

/**
 * A status line with optional progress bar. Not a live region itself (progress updates are far too
 * frequent); key changes are announced through announce() in dom.js.
 */
export function statusLine(testid, label) {
  const text = h("span", { class: "status-text" }, "Idle");
  const bar = h("progress", { max: "1", value: "0", hidden: true, "aria-label": `${label} progress` });
  const el = h("p", { class: "status-line", testid }, h("strong", {}, `${label}: `), text, " ", bar);
  return {
    el,
    /** set("Downloading…", 0.4) ; fraction null/undefined hides the bar */
    set(message, fraction = null) {
      text.textContent = message;
      if (typeof fraction === "number" && Number.isFinite(fraction)) {
        bar.hidden = false;
        bar.value = Math.max(0, Math.min(1, fraction));
      } else {
        bar.hidden = true;
      }
    },
  };
}

/** Normalise an unknown progress payload ({message|status|stage, progress 0..1 or 0..100}) for NLP init. */
export function describeProgress(p) {
  if (typeof p === "string") return { message: p, fraction: null };
  if (!p || typeof p !== "object") return { message: "Working…", fraction: null };
  // nlp-client.js sends {stage: "pyodide"|"nltk"|"data"|"ready", pct: 0..100}
  const STAGES = { pyodide: "Loading Python (Pyodide)…", nltk: "Loading NLTK…", data: "Loading NLTK data (tokenizer, stopwords, VADER)…", ready: "NLTK ready." };
  const message = p.message || p.text || STAGES[p.stage] || p.stage || p.status || "Working…";
  let fraction = typeof p.progress === "number" ? p.progress : typeof p.fraction === "number" ? p.fraction : typeof p.pct === "number" ? p.pct : null;
  if (fraction != null && fraction > 1) fraction /= 100;
  return { message: String(message), fraction };
}

const mb = (bytes) => (bytes / 1048576).toFixed(1);

/**
 * Aggregates Transformers.js progress events ({status, file, progress, loaded, total}) into one line.
 * Event docs: huggingface.co/docs/transformers.js/api/pipelines (progress_callback)
 */
export function makeModelProgress(setStatus, name) {
  const files = new Map();
  return (e) => {
    if (!e || typeof e !== "object") return;
    if (e.status === "progress_total" && typeof e.total === "number" && e.total > 0) {
      setStatus(`Downloading ${name} model: ${mb(e.loaded)} / ${mb(e.total)} MB (first use only, then cached)`, e.loaded / e.total);
      return;
    }
    if (e.status === "progress" && e.file) {
      files.set(e.file, { loaded: e.loaded || 0, total: e.total || 0 });
    } else if (e.status === "done" && e.file) {
      const f = files.get(e.file);
      if (f && f.total) f.loaded = f.total;
    } else if (e.status === "ready") {
      setStatus(`${name} model ready.`, null);
      return;
    } else if (e.status === "initiate" && !files.size) {
      setStatus(`Preparing ${name} model…`, null);
      return;
    }
    let loaded = 0;
    let total = 0;
    for (const f of files.values()) {
      loaded += f.loaded;
      total += f.total;
    }
    if (total > 0) {
      setStatus(`Downloading ${name} model: ${mb(loaded)} / ${mb(total)} MB (first use only, then cached)`, loaded / total);
    } else if (typeof e.status === "string") {
      setStatus(`${name} model: ${e.status}…`, null);
    }
  };
}

/**
 * Turn a model-loading error into a message a traveler can act on. A missing model file is served by the
 * dev/preview server as index.html, so Transformers.js fails with "Unexpected token '<'" (invalid JSON).
 */
export function friendlyModelError(err, name = "translation") {
  const raw = String(err?.message ?? err ?? "");
  if (/Unexpected token\s*'?<|is not valid JSON|not valid JSON|Could not locate file|404|Failed to fetch|NetworkError|Load failed/i.test(raw)) {
    return `The ${name} model files are missing from this site (they are created by the build and are not part of the demo fixtures). Run the full build, then reload.`;
  }
  return raw || "unknown error";
}
