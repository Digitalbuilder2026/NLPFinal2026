import { h, notice, fmt, fmtInt, pct, directionLabel, DIRECTIONS } from "../components/dom.js";
import { badge } from "../components/badge.js";
import { loadData } from "../data.js";
import { getModule, NOT_BUILT } from "../components/optional.js";
import { groupedBars, confusionTable, architectureDiagram } from "../charts.js";

function table(caption, head, rows) {
  return h(
    "div",
    { class: "table-wrap" },
    h("table", {}, h("caption", {}, caption), h("thead", {}, h("tr", {}, head.map((c) => h("th", { scope: "col" }, c)))), h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, i) => (i === 0 ? h("th", { scope: "row" }, c) : h("td", {}, c))))))),
  );
}

function bleuSection(ev) {
  const dirs = ev.bleu.directions;
  const hasChrf = DIRECTIONS.some((d) => typeof dirs[d]?.chrf === "number");
  const series = [{ name: "BLEU", color: "#1f6f8b" }, ...(hasChrf ? [{ name: "chrF", color: "#6a4c93" }] : [])];
  const sets = [...new Set(DIRECTIONS.map((d) => dirs[d]?.test_set).filter(Boolean))].join(", ");
  return h(
    "section",
    { "aria-labelledby": "ev-bleu" },
    h("h2", { id: "ev-bleu" }, "Translation quality (BLEU per direction)", " ", badge("nltk-build")),
    h("p", {}, `Scores are 0–100; higher is better. BLEU is NLTK corpus_bleu (${ev.bleu.smoothing}, tokenizer: ${ev.bleu.tokenizer}). Test set: ${sets || ev.bleu.test_set}.`),
    groupedBars({
      title: "BLEU per direction",
      testid: "eval-bleu-chart",
      groups: DIRECTIONS.map((d) => ({ label: `${directionLabel(d)} (n=${dirs[d]?.n ?? "?"})`, values: series.map((s) => (s.name === "BLEU" ? dirs[d]?.bleu : dirs[d]?.chrf)) })),
      series,
      axisLabel: "Score (0–100)",
    }),
    ev.notes?.length ? h("div", {}, h("h3", {}, "Notes"), h("ul", {}, ev.notes.map((n) => h("li", {}, n)))) : null,
    table(
      "Models evaluated (build-time PyTorch model and the ONNX port that runs in your browser)",
      ["Direction", "Build-time model", "Browser model"],
      DIRECTIONS.map((d) => [directionLabel(d), ev.models?.[d]?.build ?? "n/a", ev.models?.[d]?.browser ?? "n/a"]),
    ),
  );
}

function classBlock(title, c) {
  const rows = c.labels.map((l) => [l, fmt(c.per_label?.[l]?.precision, 3), fmt(c.per_label?.[l]?.recall, 3), fmt(c.per_label?.[l]?.f1, 3), fmtInt(c.per_label?.[l]?.support)]);
  return h(
    "div",
    {},
    h("h3", {}, title),
    h("p", {}, `Rule: ${c.rule}. n = ${fmtInt(c.n)}. `, h("strong", {}, `Accuracy ${pct(c.accuracy, 1)}`), `, macro-F1 ${fmt(c.macro_f1, 3)}.`, c.score_bands ? ` Reviewer-score bands: negative below ${c.score_bands.neg_below}, positive at or above ${c.score_bands.pos_at_or_above}.` : ""),
    confusionTable({ title: `Confusion matrix: ${title}`, labels: c.labels, matrix: c.confusion, caption: "Cells show count and percent of the actual class (row)." }),
    table(`Per-label scores: ${title}`, ["Label", "Precision", "Recall", "F1", "Support"], rows),
  );
}

function vaderSection(ev) {
  const v = ev.vader;
  return h(
    "section",
    { class: "", testid: "eval-confusion", "aria-labelledby": "ev-vader" },
    h("h2", { id: "ev-vader" }, "VADER sentiment versus review labels ", badge("nltk-build")),
    h("p", {}, `Thresholds: compound ≥ ${v.thresholds.pos} positive, ≤ ${v.thresholds.neg} negative. Labels come from the reviewer's positive/negative text fields (segment level) and score bands (review level).`),
    classBlock("Segment level (positive vs negative field)", v.segment_level),
    classBlock("Review level (score bands)", v.review_level),
  );
}

function ablationSection(ev) {
  const a = ev.masking_ablation;
  const rows = DIRECTIONS.map((d) => {
    const r = a.directions[d];
    return [directionLabel(d), fmtInt(r.n_entities), pct(r.entity_preservation_unmasked, 1), pct(r.entity_preservation_masked, 1), pct(r.placeholder_survival, 1), pct(r.fallback_rate, 1), fmt(r.bleu_unmasked, 1), fmt(r.bleu_masked, 1)];
  });
  const g = ev.gazetteer_coverage;
  return h(
    "section",
    { testid: "eval-ablation", "aria-labelledby": "ev-abl" },
    h("h2", { id: "ev-abl" }, "Entity-masking ablation ", badge("spacy-build"), " ", badge("opus-browser")),
    h("p", {}, `Does protecting place and brand names (found with spaCy) help the translator? Test set: ${a.test_set}, ${fmtInt(a.n_sentences)} sentences.`),
    h("p", { class: "muted" }, a.metric_note),
    table("Translation with and without entity masking", ["Direction", "Entities", "Preserved, unmasked", "Preserved, masked", "Placeholder survival", "Fallback rate", "BLEU unmasked", "BLEU masked"], rows),
    a.examples?.length
      ? h(
          "div",
          {},
          h("h3", {}, "Examples"),
          h("ul", {}, a.examples.map((x) => h("li", {}, h("strong", {}, directionLabel(x.direction)), ": ", h("span", { lang: x.direction.slice(0, 2) }, x.source), h("br"), "Unmasked: ", h("em", {}, x.unmasked), h("br"), "Masked: ", h("em", {}, x.masked), x.comment ? h("br") : null, x.comment ? h("span", { class: "muted" }, x.comment) : null))),
        )
      : null,
    h("h3", {}, "Gazetteer coverage"),
    table("Gazetteer entries and recall on the test mentions", ["Measure", "Value"], [
      ["Entries", fmtInt(g.n_entries)],
      ["Test mentions", fmtInt(g.test_mentions)],
      ["Recall with EntityRuler patterns", pct(g.recall_with_ruler, 1)],
      ["Recall with statistical NER only", pct(g.recall_ner_only, 1)],
      ["Entries by label", Object.entries(g.by_label).map(([k, n]) => `${k} ${n}`).join(", ")],
    ]),
  );
}

// content/evaluation.js exports method, limitations, credits (shapes vary), so render generically.
function renderContent(v) {
  if (v == null) return null;
  if (typeof v === "string") return h("p", {}, v);
  if (Array.isArray(v)) return h("ul", {}, v.map((x) => h("li", {}, typeof x === "string" ? x : renderContent(x))));
  if (typeof v === "object") {
    return h("dl", {}, Object.entries(v).flatMap(([k, val]) => [h("dt", {}, k), h("dd", {}, renderContent(val))]));
  }
  return h("p", {}, String(v));
}

function creditsTable(credits) {
  if (!Array.isArray(credits) || !credits.length) return renderContent(credits);
  return table("Credits and licenses", ["Name", "Role", "License", "Link"], credits.map((c) => [c.name ?? "", c.role ?? "", c.license ?? "", c.url ? h("a", { href: c.url, target: "_blank", rel: "noopener noreferrer" }, "Source") : ""]));
}

async function contentSection() {
  const mod = await getModule("evaluation");
  if (!mod) return h("section", {}, h("h2", {}, "Method, limitations and credits"), notice(NOT_BUILT.evaluation));
  return h(
    "section",
    { "aria-labelledby": "ev-content" },
    h("h2", { id: "ev-content" }, "Method"),
    renderContent(mod.method),
    h("h2", {}, "Limitations"),
    renderContent(mod.limitations),
    h("h2", {}, "Credits and licenses"),
    creditsTable(mod.credits),
  );
}

export async function render(root) {
  root.append(
    h("h1", {}, "Evaluation & How it works"),
    h("p", {}, "How the Traveler Translator is built, and how well each part performs. Library roles: ", badge("nltk-live"), " tokenizes and scores tone in your browser; ", badge("spacy-build"), " finds entities, lemmas and parses ahead of time; ", badge("opus-browser"), " translates."),
    h("section", { "aria-labelledby": "ev-arch" }, h("h2", { id: "ev-arch" }, "How it works"), architectureDiagram()),
  );
  const ev = await loadData("eval").catch((err) => {
    root.append(notice(err.message, "error"));
    return null;
  });
  if (ev) {
    if (ev.git_commit) root.append(h("p", { class: "small muted" }, `Build ${String(ev.git_commit).slice(0, 8)}, generated ${ev.generated_at}.`));
    if (ev.notes?.some((n) => /EXAMPLE/i.test(n))) root.append(notice("These are example values from the demo fixtures, not real results.", "warn"));
    root.append(bleuSection(ev), vaderSection(ev), ablationSection(ev));
  }
  root.append(await contentSection());
}
