// Entity masking for translation (owner: mt-engineer).
// Same algorithm as scripts/mt/masking.py; both run the shared cases in scripts/mt/masking_cases.json.
// Runs in the main thread or a worker: no DOM, no network except loadGazetteer() (same-origin /data/).

const PLACEHOLDER_RE = /XENT\s*(\d+)\s*X/gi;
const WORD_RE = /[\p{L}\p{N}\p{M}]/u;

const nfc = (s) => s.normalize("NFC");

const FOLD = { "\u2019": "'", "\u02bc": "'", "\u2018": "'", "\u00a0": " ", "\u202f": " " };

/**
 * Length-preserving per-character lower-casing (keeps UTF-16 offsets valid). Also folds, in the matching
 * copy only (original text and offsets untouched, as in masking.py): U+2019/U+02BC/U+2018 -> "'" and
 * NBSP/narrow NBSP -> " ".
 */
function lower(s) {
  let out = "";
  for (const c of s) {
    if (FOLD[c]) {
      out += FOLD[c];
      continue;
    }
    const l = c.toLowerCase();
    out += l.length === c.length ? l : c;
  }
  return out;
}

const isWord = (c) => c !== undefined && c !== "" && WORD_RE.test(c);

/** Last code point of text[0:end] / first code point of text[start:]. */
function charBefore(text, pos) {
  if (pos <= 0) return "";
  const lo = text.charCodeAt(pos - 1);
  if (lo >= 0xdc00 && lo <= 0xdfff && pos >= 2) return text.slice(pos - 2, pos);
  return text[pos - 1];
}
function charAt(text, pos) {
  if (pos >= text.length) return "";
  return String.fromCodePoint(text.codePointAt(pos));
}

/** Load gazetteer.json (same-origin). Returns {entries:[...], ...}. */
export async function loadGazetteer(url = "/data/gazetteer.json") {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`gazetteer: HTTP ${res.status}`);
  return res.json();
}

const entriesOf = (g) => (Array.isArray(g) ? g : g?.entries ?? []);

/**
 * Longest-match, case-insensitive, word-boundary, non-overlapping spans over ALL entries. mask:false
 * entries take part in the matching (they block shorter mask:true entries inside them, e.g. "Park Güell"
 * vs "Güell") and are returned with mask:false; mask() replaces only the mask:true spans.
 * Offsets (start/end) refer to NFC(text), which may differ in length from the raw input; translator.js
 * returns that NFC text as `sentences[i].source`, so highlight against `source`, not the raw input.
 * @returns {{text:string,label:string,start:number,end:number,mask:boolean,canonical?:string}[]} sorted by start
 */
export function findEntities(text, gazetteer) {
  const entries = entriesOf(gazetteer);
  text = nfc(text);
  const low = lower(text);
  const cands = []; // [start, end, entryIndex]
  entries.forEach((e, idx) => {
    const needle = lower(nfc(e.text ?? ""));
    if (!needle) return;
    const checkLeft = isWord(String.fromCodePoint(needle.codePointAt(0)));
    const checkRight = isWord(charBefore(needle, needle.length));
    let pos = low.indexOf(needle);
    while (pos !== -1) {
      const end = pos + needle.length;
      let ok = true;
      if (checkLeft && pos > 0 && isWord(charBefore(text, pos))) ok = false;
      if (ok && checkRight && end < text.length && isWord(charAt(text, end))) ok = false;
      if (ok) cands.push([pos, end, idx]);
      pos = low.indexOf(needle, pos + 1);
    }
  });
  cands.sort((a, b) => (b[1] - b[0]) - (a[1] - a[0]) || a[0] - b[0] || a[2] - b[2]);
  const taken = [];
  for (const c of cands) {
    if (taken.every((t) => c[1] <= t[0] || c[0] >= t[1])) taken.push(c);
  }
  taken.sort((a, b) => a[0] - b[0]);
  return taken.map(([start, end, idx]) => {
    const e = entries[idx];
    const item = { text: text.slice(start, end), label: e.label, start, end, mask: e.mask !== false };
    if (e.canonical) item.canonical = e.canonical;
    return item;
  });
}

/** Replace entities by XENT{n}X. @returns {{masked:string, mapping:{placeholder:string,text:string,label:string}[]}} */
export function mask(text, gazetteer) {
  text = nfc(text);
  const spans = findEntities(text, gazetteer).filter((s) => s.mask);
  let masked = "";
  let last = 0;
  const mapping = spans.map((s, n) => {
    const placeholder = `XENT${n}X`;
    masked += text.slice(last, s.start) + placeholder;
    last = s.end;
    return { placeholder, text: s.text, label: s.label };
  });
  masked += text.slice(last);
  return { masked, mapping };
}

/**
 * Restore originals. Tolerates case changes and added spaces ("xent 0 x").
 * ok=false if a placeholder is missing, duplicated or unknown (caller falls back to unmasked MT).
 */
export function unmask(text, mapping) {
  const byN = new Map();
  for (const m of mapping) {
    const g = /^XENT\s*(\d+)\s*X$/i.exec(m.placeholder);
    if (g) byN.set(Number(g[1]), m);
  }
  const counts = new Map();
  const unknown = [];
  const restored = text.replace(PLACEHOLDER_RE, (whole, d) => {
    const n = Number(d);
    if (!byN.has(n)) {
      if (!unknown.includes(n)) unknown.push(n);
      return whole;
    }
    counts.set(n, (counts.get(n) ?? 0) + 1);
    return byN.get(n).text;
  });
  const missing = [...byN.keys()].filter((n) => !counts.get(n)).sort((a, b) => a - b);
  const duplicated = [...counts.entries()].filter(([, c]) => c > 1).map(([n]) => n).sort((a, b) => a - b);
  return { text: restored, ok: !(missing.length || duplicated.length || unknown.length), missing, duplicated, unknown };
}
