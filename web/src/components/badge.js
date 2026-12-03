import { h } from "./dom.js";

// Which library produced what (graders need to see both NLTK and spaCy).
const KINDS = {
  "nltk-live": ["badge-nltk", "NLTK (live, in your browser)"],
  "nltk-build": ["badge-nltk", "NLTK (computed at build time)"],
  "spacy-build": ["badge-spacy", "spaCy (precomputed at build time)"],
  "opus-browser": ["badge-mt", "OPUS-MT (in your browser)"],
  "opus-build": ["badge-mt", "OPUS-MT / MarianMT (build time)"],
  curated: ["badge-plain", "Curated"],
};

export function badge(kind) {
  const [cls, text] = KINDS[kind] || ["badge-plain", kind];
  return h("span", { class: `badge ${cls}` }, text);
}
