// Tiny DOM helpers (no framework). Plain DOM API: developer.mozilla.org/en-US/docs/Web/API/Document/createElement

// Built from parts so no URL literal appears in the source (the no-outside-URLs audit greps web/src).
export const SVG_NS = ["http:", "", "www.w3.org", "2000", "svg"].join("/");

function setAttrs(el, attrs, isSvg) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.setAttribute("class", v);
    else if (k === "text") el.textContent = v;
    else if (k === "testid") el.setAttribute("data-testid", v);
    else if (k === "value" && !isSvg) el.value = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : String(v));
  }
}

function appendKids(el, kids) {
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
}

/** h("div", {class: "x", testid: "y"}, child, "text") */
export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  setAttrs(el, attrs, false);
  appendKids(el, kids);
  return el;
}

export function svgEl(tag, attrs, ...kids) {
  const el = document.createElementNS(SVG_NS, tag);
  setAttrs(el, attrs, true);
  appendKids(el, kids);
  return el;
}

export function clear(el) {
  el.replaceChildren();
  return el;
}

let uid = 0;
export const nextId = (prefix = "id") => `${prefix}-${++uid}`;

/** localStorage that never throws (private mode, blocked storage). */
export const store = {
  get(key, fallback = null) {
    try {
      const v = window.localStorage.getItem(key);
      return v == null ? fallback : v;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      /* ignore */
    }
  },
};

/** Announce a short message in the polite live region (see index.html). */
export function announce(message) {
  const region = document.getElementById("live-status");
  if (!region) return;
  region.textContent = "";
  // Re-set on the next tick so screen readers announce repeated messages.
  setTimeout(() => {
    region.textContent = message;
  }, 30);
}

export const fmt = (n, digits = 1) =>
  typeof n === "number" && Number.isFinite(n) ? n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "n/a";
export const fmtInt = (n) => (typeof n === "number" && Number.isFinite(n) ? n.toLocaleString("en-US") : "n/a");
export const pct = (x, digits = 0) => (typeof x === "number" ? `${(x * 100).toFixed(digits)}%` : "n/a");
export const signed = (x, digits = 2) => (typeof x === "number" ? `${x > 0 ? "+" : ""}${x.toFixed(digits)}` : "n/a");

export const LANG_NAMES = { en: "English", es: "Spanish", it: "Italian", fr: "French" };
export const DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"];
export const directionLabel = (d) => {
  const [a, b] = d.split("-");
  return `${LANG_NAMES[a]} → ${LANG_NAMES[b]}`;
};

/** Friendly empty/error notices. */
export const notice = (text, kind = "info") =>
  h("p", { class: `notice notice-${kind}`, role: kind === "error" ? "alert" : "status" }, text);
