// Translate page. Flow (doc 07 "Runtime request flow"):
// NLTK sentences/tokens (Pyodide worker) -> entity masking (gazetteer) -> OPUS-MT per sentence (Transformers.js worker)
// -> unmask -> VADER (English text) -> word breakdown + phrasebook match from build-time JSON.
import { h, clear, announce, store, notice, fmt, signed, DIRECTIONS, directionLabel, LANG_NAMES } from "../components/dom.js";
import { badge } from "../components/badge.js";
import { statusLine, describeProgress, makeModelProgress, friendlyModelError } from "../components/status.js";
import { getModule, NOT_BUILT } from "../components/optional.js";
import { tryLoadData, dataUrl } from "../data.js";
import { currentRoute } from "../router.js";

const MAX_CHARS = 500;
const TONE_THRESHOLD = -0.5;
const EXAMPLES = [
  ["en-es", "Where is the train station near La Rambla?"],
  ["en-fr", "The room was dirty and the staff were rude."],
  ["it-en", "Dov'è la stazione?"],
];
const FUNCTION_LEMMAS = new Set(["the", "a", "an", "be", "do", "i", "you", "to", "in", "of", "it", "my", "me", "is", "are", "at", "on", "and", "can", "could", "please"]);

const splitWords = (s) => s.toLowerCase().match(/\p{L}+(?:['’]\p{L}+)*/gu) || [];
const naiveSentences = (t) => (t.match(/[^.!?]+[.!?]*/g) || [t]).map((s) => s.trim()).filter(Boolean);

let nlpWarm = null; // shared init promise so idle warm-up and the click do not start Pyodide twice

/** Wrap protected entities in the output with <mark>. Entities may carry text and/or canonical. */
function highlight(output, entities) {
  const cands = new Map();
  for (const e of entities || []) {
    for (const s of [e.canonical, e.text]) if (s && s.length > 1) {
      const k = s.toLowerCase();
      if (!cands.get(k)?.mask) cands.set(k, { label: e.label || "ENTITY", mask: e.mask !== false });
    }
  }
  if (!cands.size) return [output];
  const keys = [...cands.keys()].sort((a, b) => b.length - a.length);
  const lower = output.toLowerCase();
  const spans = [];
  for (const k of keys) {
    let from = 0;
    for (;;) {
      const i = lower.indexOf(k, from);
      if (i < 0) break;
      const end = i + k.length;
      if (!spans.some((s) => i < s.end && end > s.start)) spans.push({ start: i, end, ...cands.get(k) });
      from = end;
    }
  }
  spans.sort((a, b) => a.start - b.start);
  const out = [];
  let pos = 0;
  for (const s of spans) {
    out.push(output.slice(pos, s.start));
    out.push(h("mark", { class: s.mask ? "entity" : "entity entity-free", testid: "entity-highlight", "data-label": s.label, title: s.mask ? `Protected entity (${s.label}): kept as written` : `Recognized entity (${s.label}; not protected, translated normally)` }, output.slice(s.start, s.end)));
    pos = s.end;
  }
  out.push(output.slice(pos));
  return out;
}

function panel(title, badges, ...body) {
  return h("section", { class: "panel" }, h("h3", {}, title, badges), ...body);
}

function wordBreakdown(tokens, lemmas, lang) {
  const seen = new Set();
  const words = tokens.filter((t) => {
    const k = t.toLowerCase();
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  const shown = words.slice(0, 60);
  const rows = shown.map((w) => {
    const e = lemmas?.entries?.[w.toLowerCase()];
    return h(
      "tr",
      {},
      h("th", { scope: "row", lang }, w),
      e ? [h("td", { lang }, e.lemma), h("td", {}, e.pos), h("td", {}, e.morph ? e.morph.split("|").join(" · ") : "—")] : h("td", { colspan: "3", class: "muted" }, "not in lexicon"),
    );
  });
  return h(
    "div",
    { testid: "word-breakdown" },
    h("div", { class: "table-wrap" }, h("table", {}, h("caption", {}, `Word breakdown (${LANG_NAMES[lang]})`), h("thead", {}, h("tr", {}, ["Word", "Lemma", "Part of speech", "Morphology"].map((c) => h("th", { scope: "col" }, c)))), h("tbody", {}, rows))),
    words.length > shown.length ? h("p", { class: "small muted" }, `Showing the first ${shown.length} of ${words.length} distinct words.`) : null,
    !lemmas ? notice("Lemma data is not available in this build.") : null,
  );
}

function findPhrasebookMatch(pb, lemmasEn, englishText) {
  if (!pb?.entries?.length) return null;
  const lem = (w) => lemmasEn?.entries?.[w]?.lemma?.toLowerCase() ?? w;
  const mine = new Set(splitWords(englishText).map(lem).filter((l) => !FUNCTION_LEMMAS.has(l)));
  if (!mine.size) return null;
  let best = null;
  for (const e of pb.entries) {
    const content = (e.lemmas || []).map((l) => l.toLowerCase()).filter((l) => !FUNCTION_LEMMAS.has(l));
    if (!content.length) continue;
    const shared = content.filter((l) => mine.has(l)).length;
    const score = shared / content.length;
    const coverage = shared / mine.size;
    if (shared >= Math.min(2, content.length) && score >= 0.6 && coverage >= 0.5 && (!best || score + coverage > best.score)) best = { entry: e, score: score + coverage };
  }
  return best?.entry ?? null;
}

function politeAlternative(pb, pair) {
  const entries = pb?.entries || [];
  const e = entries.find((x) => /please|could you/i.test(x.en) && (x.category === "basics" || x.category === "problems")) || entries.find((x) => /please/i.test(x.en));
  if (!e) return null;
  return h("p", { class: "small" }, "A polite phrase you could use instead: ", h("span", { lang: "en" }, `“${e.en}”`), e.translations?.[pair] ? [" / ", h("span", { lang: pair }, `“${e.translations[pair]}”`)] : null);
}

export async function render(root) {
  const saved = store.get("tt.direction");
  let direction = DIRECTIONS.includes(saved) ? saved : "en-es";
  let runId = 0;
  let lastOutput = "";

  const select = h("select", { id: "direction", testid: "direction-select" }, DIRECTIONS.map((d) => h("option", { value: d, selected: d === direction }, directionLabel(d))));
  const swap = h("button", { type: "button", class: "secondary", testid: "swap-button", "aria-label": "Swap languages" }, "⇄ Swap");
  const input = h("textarea", { id: "source", testid: "source-text", maxlength: MAX_CHARS, rows: "5", "aria-describedby": "counter hint", autocomplete: "off", spellcheck: "true" });
  const counter = h("span", { id: "counter", class: "counter", testid: "char-counter" }, `0 / ${MAX_CHARS}`);
  const go = h("button", { type: "button", testid: "translate-button" }, "Translate");
  const copy = h("button", { type: "button", class: "secondary", hidden: true }, "Copy translation");
  const nlpStatus = statusLine("nlp-status", "NLTK (Pyodide)");
  const mtStatus = statusLine("mt-status", "Translation model");
  const output = h("div", { class: "output", testid: "translation-output", "aria-live": "polite", "aria-busy": "false", lang: direction.split("-")[1] }, h("p", { class: "muted" }, "Your translation will appear here."));
  const analysis = h("div", { testid: "analysis-panel", hidden: true });
  const examples = h("div", { class: "chips" }, EXAMPLES.map(([d, text]) => h("button", { type: "button", class: "secondary", onclick: () => { setDirection(d); input.value = text; updateCounter(); input.focus(); } }, `${directionLabel(d)}: ${text}`)));

  mtStatus.set("Not loaded yet. The first use of a language pair downloads its model once; it is then cached.");
  nlpStatus.set("Not loaded yet. NLTK starts loading when the page is idle.");

  function updateCounter() {
    const n = input.value.length;
    counter.textContent = n >= MAX_CHARS ? `${n} / ${MAX_CHARS} (limit reached)` : `${n} / ${MAX_CHARS}`;
    counter.classList.toggle("warn", n >= MAX_CHARS * 0.9);
  }
  function setDirection(d) {
    direction = d;
    select.value = d;
    output.lang = d.split("-")[1];
    store.set("tt.direction", d);
    scheduleWarm();
  }

  // ---- warm-up (idle): NLTK and the selected model pair ----
  async function warmNlp() {
    const nlp = await getModule("nlp-client");
    if (!nlp) return nlpStatus.set(NOT_BUILT["nlp-client"]);
    if (nlp.isNlpReady?.()) return nlpStatus.set("NLTK ready (tokenizer, stopwords, VADER).");
    nlpWarm ??= nlp.initNlp({ onProgress: (p) => { const { message, fraction } = describeProgress(p); nlpStatus.set(message, fraction); } });
    nlpStatus.set("Loading Python (Pyodide) and NLTK…");
    try {
      await nlpWarm;
      nlpStatus.set("NLTK ready (tokenizer, stopwords, VADER).");
    } catch (err) {
      nlpWarm = null;
      nlpStatus.set(`NLTK could not start: ${err.message}. A simple sentence splitter is used instead.`);
      throw err;
    }
  }
  async function warmModel() {
    const tr = await getModule("translator");
    if (!tr) return mtStatus.set(NOT_BUILT.translator);
    if (tr.isLoaded?.(direction)) return mtStatus.set(`${directionLabel(direction)} model ready.`);
    const name = directionLabel(direction);
    mtStatus.set(`Preparing ${name} model…`);
    try {
      await tr.preload(direction, makeModelProgress((m, f) => mtStatus.set(m, f), name));
      mtStatus.set(`${name} model ready.`);
    } catch (err) {
      mtStatus.set(`Could not load the ${name} model: ${friendlyModelError(err, name)}`);
    }
  }
  // The page nodes are attached to the root only at the end of render(), and requestIdleCallback can fire before
  // that. `input.isConnected` is true only while this Translate page is on screen, so it covers both "not mounted
  // yet" (retry) and "user navigated away" (stop). Fix for BUG-1 (warm-up was silently skipped).
  const onScreen = () => input.isConnected && currentRoute() === "translate";
  let warmTimer;
  function scheduleWarm() {
    clearTimeout(warmTimer);
    warmTimer = setTimeout(() => {
      if (!onScreen()) return;
      warmModel();
    }, 400);
  }
  let warmStarted = false;
  function startIdleWarm(tries = 0) {
    if (warmStarted) return;
    if (!onScreen()) {
      // Not mounted yet: retry briefly. After ~5 s give up (user left Translate); run() still warms on demand.
      if (tries < 20 && currentRoute() === "translate") setTimeout(() => startIdleWarm(tries + 1), 250);
      return;
    }
    warmStarted = true;
    warmNlp().catch(() => {}); // idempotent: shares nlpWarm with run()
    warmModel();
  }
  // https://developer.mozilla.org/en-US/docs/Web/API/Window/requestIdleCallback ; the timeout stops it starving.
  if (window.requestIdleCallback) window.requestIdleCallback(() => startIdleWarm(), { timeout: 2000 });
  else setTimeout(() => startIdleWarm(), 500);

  // ---- main action ----
  async function run() {
    const text = input.value.trim();
    if (!text) {
      output.replaceChildren(h("p", { class: "muted" }, "Type some text first."));
      announce("Type some text first.");
      input.focus();
      return;
    }
    const me = ++runId;
    const [src, tgt] = direction.split("-");
    const dir = direction;
    go.disabled = true;
    output.setAttribute("aria-busy", "true");
    copy.hidden = true;
    analysis.hidden = true;
    output.replaceChildren(h("p", { class: "muted" }, "Working…"));
    announce("Translating");
    const stale = () => me !== runId || !root.isConnected;

    try {
      // 1. NLTK: sentences and tokens
      let sentences = null;
      let nltk = null;
      const nlp = await getModule("nlp-client");
      if (nlp) {
        try {
          await warmNlp();
          nltk = await nlp.analyze(text, src);
          sentences = nltk.sentences?.map((s) => s.text).filter(Boolean);
        } catch (err) {
          nltk = null;
        }
      } else nlpStatus.set(NOT_BUILT["nlp-client"]);
      if (!sentences?.length) sentences = naiveSentences(text);
      if (stale()) return;

      // 2. Translation
      const tr = await getModule("translator");
      if (!tr) {
        output.replaceChildren(notice(NOT_BUILT.translator));
        return;
      }
      const ent = await getModule("entities");
      let gazetteer = null;
      if (ent) {
        try {
          gazetteer = await ent.loadGazetteer();
        } catch {
          gazetteer = null;
        }
      }
      const name = directionLabel(dir);
      mtStatus.set(`Translating (${name})…`);
      const res = await tr.translateSentences(sentences, dir, { mask: !!gazetteer, gazetteer, onProgress: makeModelProgress((m, f) => mtStatus.set(m, f), name) });
      if (stale()) return;
      mtStatus.set(`${name} model ready. Translated in ${fmt((res.ms ?? 0) / 1000, 1)} s.`);
      lastOutput = res.text ?? res.sentences.map((s) => s.output).join(" ");
      output.replaceChildren(...res.sentences.map((s) => h("p", { lang: tgt }, highlight(s.output, s.entities))));
      copy.hidden = false;
      announce("Translation ready");

      // 3. Analysis panel
      await showAnalysis({ text, src, tgt, res, nltk, nlp, stale });
    } catch (err) {
      if (stale()) return;
      console.error(err);
      const msg = friendlyModelError(err, directionLabel(dir));
      output.replaceChildren(notice(`Translation failed: ${msg}`, "error"));
      mtStatus.set(`Error: ${msg}`);
      announce("Translation failed");
    } finally {
      if (me === runId) {
        go.disabled = false;
        output.setAttribute("aria-busy", "false");
      }
    }
  }

  async function showAnalysis({ text, src, tgt, res, nltk, nlp, stale }) {
    const [lemmas, lemmasEn, pb] = await Promise.all([tryLoadData(`lemmas_${src}`), src === "en" ? null : tryLoadData("lemmas_en"), tryLoadData("phrasebook")]);
    const lemEn = src === "en" ? lemmas : lemmasEn;
    // VADER is English-only: score the English side (English pivot for X -> EN).
    const englishText = src === "en" ? text : lastOutput;
    let vader = src === "en" ? nltk?.vader ?? null : null;
    if (!vader && nlp) {
      try {
        vader = await nlp.vader(englishText);
      } catch {
        vader = null;
      }
    }
    if (stale()) return;

    const tokenLists = nltk?.sentences?.map((s) => s.tokens || []) ?? [];
    const allTokens = tokenLists.flat().filter((t) => t.is_alpha !== false && /\p{L}/u.test(t.text)).map((t) => t.text);
    const wordList = allTokens.length ? allTokens : splitWords(text);

    const parts = [];
    parts.push(
      panel(
        "Sentences",
        [badge("nltk-live"), " ", badge("opus-browser")],
        h("ol", { class: "aligned" }, res.sentences.map((s) => h("li", {}, h("span", { lang: src }, s.source), h("br"), h("span", { lang: tgt }, s.output), s.masked && s.masked !== s.source ? h("span", { class: "small muted" }, h("br"), `Sent to the model as: ${s.masked}`) : null, s.fallback ? h("span", { class: "small muted" }, h("br"), "A placeholder was lost, so this sentence was translated again without entity protection.") : null))),
      ),
    );
    parts.push(
      panel(
        "Tokens",
        badge("nltk-live"),
        tokenLists.length
          ? [h("p", { class: "small muted" }, "Dashed, dimmed tokens are stopwords."), ...tokenLists.map((toks) => h("ul", { class: "tokens", lang: src }, toks.map((t) => h("li", { class: t.is_stop ? "stop" : "", title: t.is_stop ? "stopword" : "" }, t.text))))]
          : h("p", { class: "muted" }, "NLTK tokens are not available (the NLTK component is not ready)."),
      ),
    );

    const tone = [];
    if (vader) {
      const label = vader.compound >= 0.05 ? "positive" : vader.compound <= -0.05 ? "negative" : "neutral";
      tone.push(
        h("p", { testid: "vader-score" }, `compound ${signed(vader.compound)} (${label}); positive ${fmt(vader.pos, 3)}, neutral ${fmt(vader.neu, 3)}, negative ${fmt(vader.neg, 3)}`),
        h("p", { class: "small muted" }, src === "en" ? "VADER scored your English input." : `VADER (English pivot): scored on the English translation, because VADER only knows English.`),
      );
      if (vader.compound <= TONE_THRESHOLD) {
        const pairLang = src === "en" ? tgt : src;
        tone.push(h("div", { class: "tone-warning", testid: "tone-warning", role: "note" }, h("strong", {}, "Tone warning: "), "this text sounds strongly negative and may come across as rude. ", politeAlternative(pb, pairLang)));
        announce("Tone warning: this text sounds strongly negative.");
      }
    } else tone.push(h("p", { class: "muted" }, "VADER is not available (the NLTK component is not ready)."));
    parts.push(panel(src === "en" ? "Tone (VADER)" : "Tone (VADER, English pivot)", badge("nltk-live"), ...tone));

    parts.push(panel("Word breakdown", badge("spacy-build"), h("p", { class: "small muted" }, "Lemma, part of speech and morphology come from spaCy, precomputed at build time. Words outside the lexicon are not guessed."), wordBreakdown(wordList, lemmas, src)));

    const match = findPhrasebookMatch(pb, lemEn, englishText);
    parts.push(
      panel(
        "Phrasebook match",
        [badge("spacy-build"), " ", badge("nltk-build")],
        match
          ? h(
              "div",
              { testid: "phrasebook-match" },
              h("p", { lang: "en" }, h("strong", {}, match.en)),
              h("ul", {}, ["es", "it", "fr"].map((l) => h("li", {}, `${LANG_NAMES[l]}: `, h("span", { lang: l }, match.translations?.[l] ?? "n/a")))),
              match.svg ? h("div", { class: "parse-scroll" }, h("img", { class: "parse-img", src: dataUrl(match.svg), loading: "lazy", alt: `Dependency parse of: ${match.en}` })) : null,
              h("p", { class: "small muted" }, "Matched by lemma overlap on the English side."),
            )
          : h("p", { class: "muted" }, "No phrasebook entry matches this text closely."),
      ),
    );
    clear(analysis).append(h("h2", {}, "Analysis"), ...parts);
    analysis.hidden = false;
  }

  // ---- events ----
  select.addEventListener("change", () => setDirection(select.value));
  swap.addEventListener("click", () => {
    const [a, b] = direction.split("-");
    setDirection(`${b}-${a}`);
    if (lastOutput) {
      input.value = lastOutput.slice(0, MAX_CHARS);
      updateCounter();
      output.replaceChildren(h("p", { class: "muted" }, "Languages swapped. The previous translation is now the input."));
      analysis.hidden = true;
      copy.hidden = true;
      lastOutput = "";
    }
    announce(`Direction: ${directionLabel(direction)}`);
  });
  input.addEventListener("input", updateCounter);
  go.addEventListener("click", run);
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(lastOutput);
      announce("Copied to the clipboard");
      copy.textContent = "Copied";
    } catch {
      announce("Copy failed. Select the text and press Ctrl+C.");
      copy.textContent = "Copy failed";
    }
    setTimeout(() => (copy.textContent = "Copy translation"), 2000);
  });

  root.append(
    h("h1", {}, "Translate"),
    h("p", { id: "hint" }, "Type up to 500 characters and press Translate. Everything runs in your browser; nothing is sent to a server. ", badge("nltk-live"), " ", badge("spacy-build"), " ", badge("opus-browser")),
    h("div", { class: "row" }, h("div", { class: "grow field" }, h("label", { for: "direction" }, "Direction"), select), h("div", { class: "field" }, swap)),
    h("div", { class: "field" }, h("label", { for: "source" }, "Text to translate"), input, counter),
    h("div", { class: "row field" }, go, copy),
    h("p", { class: "small muted" }, "Try an example:"),
    examples,
    h("div", { role: "group", "aria-label": "Loading status" }, nlpStatus.el, mtStatus.el),
    h("h2", {}, "Translation"),
    output,
    analysis,
  );
  updateCounter();
}
