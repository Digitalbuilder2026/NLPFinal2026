import { h, clear, notice, fmtInt } from "../components/dom.js";
import { badge } from "../components/badge.js";
import { loadData, tryLoadData, dataUrl } from "../data.js";

const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const words = (s) => norm(s).match(/[a-z0-9']+/g) || [];

function sourceBadge(entry) {
  const [kind, term] = (entry.source || "curated").split(/:(.*)/s);
  const count = entry.evidence?.count;
  if (kind === "collocation") return [badge("nltk-build"), ` collocation "${term}"${count != null ? `, ${fmtInt(count)} mentions in reviews` : ""}`];
  if (kind === "ner") return [badge("spacy-build"), ` named entity "${term}"${count != null ? `, ${fmtInt(count)} mentions` : ""}${entry.evidence?.city ? ` (${entry.evidence.city})` : ""}`];
  return [badge("curated"), " hand-written phrase"];
}

function card(e) {
  const t = e.translations || {};
  return h(
    "li",
    { class: "card pb-entry", testid: "phrasebook-entry", "data-id": e.id },
    h("p", { class: "en", lang: "en" }, e.en),
    h(
      "dl",
      {},
      h("dt", {}, "Spanish"),
      h("dd", { lang: "es" }, t.es || "n/a"),
      h("dt", {}, "Italian"),
      h("dd", { lang: "it" }, t.it || "n/a"),
      h("dt", {}, "French"),
      h("dd", { lang: "fr" }, t.fr || "n/a"),
    ),
    h("p", { class: "small" }, h("strong", {}, "Category: "), e.category, " · ", sourceBadge(e)),
    e.noun_chunks?.length ? h("p", { class: "small" }, h("strong", {}, "Noun chunks "), badge("spacy-build"), ": ", e.noun_chunks.join(", ")) : null,
    e.svg
      ? h("div", {}, h("p", { class: "small" }, h("strong", {}, "Dependency parse "), badge("spacy-build")), h("div", { class: "parse-scroll", tabindex: "0", role: "region", "aria-label": `Dependency parse of: ${e.en} (scrolls sideways)` }, h("img", { class: "parse-img", src: dataUrl(e.svg), loading: "lazy", alt: `Dependency parse of: ${e.en}` })))
      : null,
  );
}

export async function render(root) {
  root.append(h("h1", {}, "Phrasebook"));
  const pb = await loadData("phrasebook").catch((err) => {
    root.append(notice(err.message, "error"));
    return null;
  });
  if (!pb) return;
  const lemmasEn = await tryLoadData("lemmas_en");
  const lemmaOf = (w) => lemmasEn?.entries?.[w]?.lemma?.toLowerCase() ?? w;

  const search = h("input", { id: "pb-search", type: "search", testid: "phrasebook-search", autocomplete: "off", "aria-describedby": "pb-help" });
  const cat = h(
    "select",
    { id: "pb-cat", testid: "phrasebook-category" },
    h("option", { value: "" }, "All categories"),
    (pb.categories || []).map((c) => h("option", { value: c }, c)),
  );
  const count = h("p", { class: "muted", role: "status" });
  const list = h("ul", { class: "pb-grid" });
  const PAGE = 24; // render in pages: 94 cards with parse images make a very long page, especially at 360 px
  const more = h("button", { type: "button", class: "secondary", hidden: true }, "Show more phrases");

  const apply = () => {
    const q = norm(search.value.trim());
    const qWords = words(q);
    const qLemmas = qWords.map(lemmaOf);
    const shown = pb.entries.filter((e) => {
      if (cat.value && e.category !== cat.value) return false;
      if (!q) return true;
      const hay = norm([e.en, e.translations?.es, e.translations?.it, e.translations?.fr, e.category].join(" "));
      if (hay.includes(q)) return true;
      // lemma search: "booked" finds phrases with lemma "book"
      const lem = new Set((e.lemmas || []).map((l) => l.toLowerCase()));
      return qLemmas.length > 0 && qLemmas.every((l) => lem.has(l));
    });
    const first = shown.slice(0, PAGE);
    clear(list).append(...first.map(card));
    more.hidden = shown.length <= PAGE;
    more.onclick = () => {
      list.append(...shown.slice(list.children.length, list.children.length + PAGE).map(card));
      more.hidden = list.children.length >= shown.length;
      count.textContent = `${list.children.length} of ${shown.length} matching phrases shown (${pb.entries.length} in total)`;
    };
    count.textContent = shown.length ? (shown.length > PAGE ? `${first.length} of ${shown.length} matching phrases shown (${pb.entries.length} in total)` : `${shown.length} of ${pb.entries.length} phrases`) : "No phrases match. Try another word or clear the category.";
  };
  let timer;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(apply, 150);
  });
  cat.addEventListener("change", apply); // the role="status" count line is the only announcement

  root.append(
    h("p", {}, "Traveler phrases mined from hotel-review collocations (", badge("nltk-build"), ") and annotated with spaCy lemmas, noun chunks and parses (", badge("spacy-build"), "), pre-translated with MarianMT (", badge("opus-build"), ")."),
    h(
      "div",
      { class: "row" },
      h("div", { class: "grow field" }, h("label", { for: "pb-search" }, "Search by word or lemma"), search, h("p", { id: "pb-help", class: "small muted" }, "Example: station, booked (finds the lemma book), desayuno.")),
      h("div", { class: "field" }, h("label", { for: "pb-cat" }, "Category"), cat),
    ),
    count,
    list,
    h("div", { class: "field" }, more),
  );
  apply();
}
