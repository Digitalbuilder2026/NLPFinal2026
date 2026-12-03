import { h, clear, notice, announce, store, fmt, fmtInt, signed } from "../components/dom.js";
import { badge } from "../components/badge.js";
import { loadData } from "../data.js";
import { barChart, divergingBars } from "../charts.js";

const empty = () => h("p", { class: "muted" }, "No data for this section in the current build.");

function section(testid, title, badges, ...body) {
  const id = `ins-${testid}`;
  return h("section", { class: "panel", testid, "aria-labelledby": id }, h("h2", { id }, title, badges), ...body);
}

const entityBars = (title, list, color) =>
  list?.length ? barChart({ title, items: list.map((e) => ({ label: e.text, value: e.count })), axisLabel: "Mentions in sampled reviews", valueHeader: "Mentions", color }) : empty();

function renderCity(name, c) {
  const nl = c?.nltk ?? {};
  const sp = c?.spacy ?? {};
  const v = c?.vader ?? {};
  const bar = (title, list, extra = {}) =>
    list?.length ? barChart({ title, items: list.map((t) => ({ label: t.term, value: t.count })), axisLabel: "Occurrences", valueHeader: "Count", ...extra }) : empty();

  const phraseDiv = (title, list) =>
    list?.length
      ? divergingBars({
          title,
          items: list.map((p) => ({ label: `${p.term} (n=${p.count})`, value: p.mean_compound, count: p.count })),
          axisLabel: "Mean VADER compound of sentences containing the phrase",
          extraCols: [{ header: "Count", get: (d) => fmtInt(d.count) }],
        })
      : empty();

  const labelCounts = v.label_counts ?? {};
  return h(
    "div",
    {},
    h("p", { class: "muted" }, `${fmtInt(c?.n_reviews)} sampled reviews · average reviewer score ${fmt(c?.avg_reviewer_score, 2)} · ${fmtInt(nl.n_tokens)} tokens`),

    section("insights-top-words", "Top words and bigrams", badge("nltk-build"), h("div", { class: "grid2" }, bar("Top words (stopwords removed)", (nl.top_words ?? []).slice(0, 15)), bar("Top bigrams", (nl.top_bigrams ?? []).slice(0, 15), { color: "#6a4c93" })), nl.top_trigrams?.length ? h("p", {}, h("strong", {}, "Top trigrams: "), nl.top_trigrams.slice(0, 10).map((t) => `${t.term} (${fmtInt(t.count)})`).join(", ")) : null),

    section(
      "insights-key-phrases",
      "Key phrases (collocations)",
      badge("nltk-build"),
      nl.key_phrases?.length
        ? barChart({
            title: `Key phrases ranked by ${nl.key_phrases[0].measure === "likelihood_ratio" ? "likelihood ratio" : nl.key_phrases[0].measure}`,
            items: nl.key_phrases.slice(0, 15).map((k) => ({ label: k.term, value: k.score, display: `${fmt(k.score, 1)} (n=${fmtInt(k.count)})` })),
            axisLabel: "Association score (higher = stronger collocation)",
            valueHeader: "Score (count)",
            valueFmt: (x) => fmt(x, 1),
          })
        : empty(),
    ),

    section("insights-praise-complaints", "Praise versus complaints", [badge("nltk-build"), " "], h("p", { class: "small muted" }, "Phrases scored with VADER on the sentences that contain them."), h("div", { class: "grid2" }, h("div", {}, h("h3", {}, "Praise"), phraseDiv("Praise phrases", nl.pos_phrases)), h("div", {}, h("h3", {}, "Complaints"), phraseDiv("Complaint phrases", nl.neg_phrases)))),

    section(
      "insights-vader",
      "VADER sentiment summary",
      badge("nltk-build"),
      h(
        "div",
        { class: "table-wrap" },
        h(
          "table",
          {},
          h("caption", {}, `VADER on ${fmtInt(v.n_sentences)} sentences`),
          h("tbody", {}, [
            ["Mean compound (all sentences)", signed(v.mean_compound)],
            ["Positive / neutral / negative sentences", `${fmtInt(labelCounts.pos)} / ${fmtInt(labelCounts.neu)} / ${fmtInt(labelCounts.neg)}`],
            ["Mean compound of the positive-review field", signed(v.mean_compound_positive_field)],
            ["Mean compound of the negative-review field", signed(v.mean_compound_negative_field)],
            ["Correlation with reviewer score", fmt(v.score_correlation, 2)],
          ].map(([k, val]) => h("tr", {}, h("th", { scope: "row" }, k), h("td", {}, val)))),
        ),
      ),
    ),

    section("insights-brands", "Hotel brands", badge("spacy-build"), h("p", { class: "small muted" }, "Found with the EntityRuler (label BRAND)."), entityBars("Hotel brands mentioned", sp.brands, "#1f6f8b")),

    section("insights-landmarks", "Landmarks and transport", badge("spacy-build"), h("p", { class: "small muted" }, "EntityRuler labels LANDMARK and TRANSPORT."), h("div", { class: "grid2" }, entityBars("Landmarks", sp.landmarks, "#1f6f8b"), entityBars("Transport", sp.transport, "#6a4c93"))),

    section(
      "insights-entities",
      "Statistical NER entities",
      badge("spacy-build"),
      sp.entities?.length
        ? barChart({ title: "Most frequent named entities (spaCy NER)", items: sp.entities.slice(0, 15).map((e) => ({ label: `${e.text} (${e.label})`, value: e.count })), axisLabel: "Mentions", valueHeader: "Mentions" })
        : empty(),
    ),

    section(
      "insights-aspects",
      "Aspects with sentiment",
      [badge("spacy-build"), " ", badge("nltk-build")],
      h("p", { class: "small muted" }, "Noun-chunk aspects found by spaCy, scored by VADER."),
      sp.aspects?.length
        ? divergingBars({
            title: "Aspect sentiment (mean VADER compound)",
            items: sp.aspects.map((a) => ({ label: `${a.aspect} (n=${a.count})`, value: a.mean_compound, a })),
            axisLabel: "Mean compound of sentences mentioning the aspect",
            extraCols: [
              { header: "Count", get: (d) => fmtInt(d.a.count) },
              { header: "Positive share", get: (d) => fmt(d.a.pos_share, 2) },
              { header: "Negative share", get: (d) => fmt(d.a.neg_share, 2) },
              { header: "Share in negative-review field", get: (d) => fmt(d.a.negative_field_share, 2) },
            ],
          })
        : empty(),
    ),

    section(
      "insights-aspect-pairs",
      "Aspect pairs (adjective + noun)",
      badge("spacy-build"),
      sp.aspect_pairs?.length
        ? divergingBars({
            title: 'Pairs such as "dirty bathroom" (amod dependency)',
            items: sp.aspect_pairs.map((p) => ({ label: `${p.modifier} ${p.head} (n=${p.count})`, value: p.mean_compound, p })),
            axisLabel: "Mean compound of sentences with the pair",
            extraCols: [{ header: "Count", get: (d) => fmtInt(d.p.count) }],
          })
        : empty(),
    ),
  );
}

export async function render(root) {
  root.append(h("h1", {}, "Insights"));
  const data = await loadData("insights").catch((err) => {
    root.append(notice(err.message, "error"));
    return null;
  });
  if (!data) return;
  const cities = Object.keys(data.cities);
  const saved = store.get("tt.city");
  const select = h("select", { id: "city", testid: "insights-city-select" }, cities.map((c) => h("option", { value: c, selected: c === (saved && cities.includes(saved) ? saved : cities[0]) }, c)));
  const body = h("div");
  const show = () => {
    store.set("tt.city", select.value);
    clear(body).append(renderCity(select.value, data.cities[select.value]));
    announce(`Showing insights for ${select.value}`);
  };
  select.addEventListener("change", show);
  const synthetic = data.corpus?.revision === "SYNTHETIC-EXAMPLE";
  root.append(
    h("p", {}, `What ${fmtInt(data.corpus?.n_reviews)} sampled hotel reviews (${data.corpus?.dataset}) say about each city. Each section shows whether NLTK or spaCy produced it.`),
    synthetic ? notice("These are synthetic example values (demo fixtures), not real results.", "warn") : null,
    h("div", { class: "field" }, h("label", { for: "city" }, "City"), select),
    body,
  );
  clear(body).append(renderCity(select.value, data.cities[select.value]));
}
