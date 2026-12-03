// Hand-built inline SVG charts (D8: no chart library, no CDN). Every chart has a title, an axis label,
// value labels on the bars (colour is never the only signal) and a <details> data-table fallback.
import { h, svgEl, nextId, fmt, fmtInt, signed } from "./components/dom.js";

const W = 360; // viewBox width; CSS scales it up to a readable max width on desktop
const ROW = 38;
const COLORS = { main: "#1f6f8b", second: "#6a4c93", pos: "#1f6f8b", neg: "#b35900" };

const truncate = (s, n = 46) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);

function figure({ title, caption, svg, table, testid }) {
  const head = h("tr", {}, table.head.map((c) => h("th", { scope: "col" }, c)));
  const rows = table.rows.map((r) => h("tr", {}, r.map((c, i) => (i === 0 ? h("th", { scope: "row" }, c) : h("td", {}, c)))));
  return h(
    "figure",
    { class: "chart", testid },
    h("figcaption", { class: "chart-title" }, title),
    caption ? h("p", { class: "chart-caption" }, caption) : null,
    svg,
    h(
      "details",
      { class: "chart-data" },
      h("summary", {}, "Show data table"),
      h("div", { class: "table-wrap" }, h("table", {}, h("thead", {}, head), h("tbody", {}, rows))),
    ),
  );
}

function svgRoot(height, title, desc) {
  const tid = nextId("ct");
  const did = nextId("cd");
  return svgEl(
    "svg",
    { viewBox: `0 0 ${W} ${height}`, class: "chart-svg", role: "img", "aria-labelledby": `${tid} ${did}`, preserveAspectRatio: "xMinYMin meet" },
    svgEl("title", { id: tid }, title),
    svgEl("desc", { id: did }, desc),
  );
}

function axisLabel(svg, y, text) {
  svg.append(svgEl("text", { x: W / 2, y, "text-anchor": "middle", class: "chart-axis" }, text));
}

/**
 * Horizontal bar chart, sorted by value (descending) unless sort=false.
 * items: [{label, value, display?}]; valueFmt formats the value label.
 */
export function barChart({ title, items, axisLabel: axis, valueFmt = fmtInt, color = COLORS.main, sort = true, max, testid, caption, valueHeader = "Value", limit = 15 }) {
  const all = (sort ? [...items].sort((a, b) => b.value - a.value) : items).filter((d) => typeof d.value === "number");
  const data = all.slice(0, limit); // the chart shows the top `limit` bars; the data table keeps every row
  const top = Math.max(max ?? 0, ...data.map((d) => d.value), 1e-9);
  const height = data.length * ROW + 26;
  const desc = data.map((d) => `${d.label}: ${d.display ?? valueFmt(d.value)}`).join("; ");
  const svg = svgRoot(height, title, `Horizontal bar chart. ${axis}. ${desc}`);
  const barMax = W - 70;
  data.forEach((d, i) => {
    const y = i * ROW;
    const w = Math.max(2, (d.value / top) * barMax);
    svg.append(
      svgEl("text", { x: 0, y: y + 14, class: "chart-label" }, truncate(d.label), svgEl("title", {}, d.label)),
      svgEl("rect", { x: 0, y: y + 20, width: w.toFixed(1), height: 12, rx: 2, fill: color, "data-bar": "" }),
      svgEl("text", { x: (w + 6).toFixed(1), y: y + 31, class: "chart-value" }, d.display ?? valueFmt(d.value)),
    );
  });
  axisLabel(svg, height - 4, axis);
  return figure({
    title,
    caption: all.length > data.length ? `${caption ? `${caption} ` : ""}Showing the top ${data.length} of ${all.length}; the data table lists all ${all.length}.` : caption,
    svg,
    testid,
    table: { head: ["Item", valueHeader], rows: all.map((d) => [d.label, d.display ?? valueFmt(d.value)]) },
  });
}

/**
 * Grouped horizontal bars: groups [{label, values:[v per series]}], series [{name, color}].
 * Fixed 0..domainMax scale so groups are comparable. Value labels carry the series name.
 */
export function groupedBars({ title, groups, series, axisLabel: axis, domainMax = 100, valueFmt = (v) => fmt(v, 1), testid, caption }) {
  const per = 14;
  const rowH = 22 + series.length * per;
  const height = groups.length * rowH + 40;
  const svg = svgRoot(
    height,
    title,
    `Grouped bar chart. ${axis}. ` + groups.map((g) => `${g.label}: ` + series.map((s, i) => `${s.name} ${g.values[i] == null ? "n/a" : valueFmt(g.values[i])}`).join(", ")).join("; "),
  );
  const barMax = W - 110;
  groups.forEach((g, gi) => {
    const y = gi * rowH;
    svg.append(svgEl("text", { x: 0, y: y + 13, class: "chart-label" }, g.label));
    series.forEach((s, si) => {
      const v = g.values[si];
      const by = y + 19 + si * per;
      if (typeof v !== "number") {
        svg.append(svgEl("text", { x: 0, y: by + 10, class: "chart-value" }, `${s.name}: n/a`));
        return;
      }
      const w = Math.max(2, (Math.min(v, domainMax) / domainMax) * barMax);
      svg.append(
        svgEl("rect", { x: 0, y: by, width: w.toFixed(1), height: 10, rx: 2, fill: s.color, "data-bar": si === 0 ? "" : null }), // only the primary series is marked: one bar per group
        svgEl("text", { x: (w + 6).toFixed(1), y: by + 9, class: "chart-value" }, `${s.name} ${valueFmt(v)}`),
      );
    });
  });
  // legend as text so it works without colour
  const ly = height - 20;
  series.forEach((s, i) => {
    const x = 6 + i * 110;
    svg.append(svgEl("rect", { x, y: ly - 9, width: 10, height: 10, fill: s.color }), svgEl("text", { x: x + 15, y: ly, class: "chart-axis legend" }, s.name));
  });
  axisLabel(svg, height - 3, axis);
  return figure({
    title,
    caption,
    svg,
    testid,
    table: { head: ["Group", ...series.map((s) => s.name)], rows: groups.map((g) => [g.label, ...g.values.map((v) => (v == null ? "n/a" : valueFmt(v)))]) },
  });
}

/**
 * Diverging bars around zero. items: [{label, value, note?}], domain [-1, 1] by default.
 * Positive = blue bar to the right, negative = orange bar to the left; the signed value is always printed.
 */
export function divergingBars({ title, items, axisLabel: axis, domain = [-1, 1], testid, caption, valueHeader = "Mean compound", extraCols = [], limit = 15 }) {
  const all = items.filter((d) => typeof d.value === "number");
  const data = all.slice(0, limit); // chart: first `limit` items; data table: all of them
  const span = Math.max(Math.abs(domain[0]), Math.abs(domain[1]));
  const cx = W / 2;
  const half = cx - 48;
  const height = data.length * ROW + 40;
  const svg = svgRoot(height, title, `Diverging bar chart. ${axis}. ` + data.map((d) => `${d.label}: ${signed(d.value)}`).join("; "));
  svg.append(svgEl("line", { x1: cx, x2: cx, y1: 0, y2: data.length * ROW + 2, class: "chart-zero" }));
  data.forEach((d, i) => {
    const y = i * ROW;
    const len = Math.max(2, (Math.min(Math.abs(d.value), span) / span) * half);
    const positive = d.value >= 0;
    svg.append(
      svgEl("text", { x: 0, y: y + 14, class: "chart-label" }, truncate(d.label)),
      svgEl("rect", { x: positive ? cx : cx - len, y: y + 20, width: len.toFixed(1), height: 12, rx: 2, fill: positive ? COLORS.pos : COLORS.neg }),
      svgEl("text", { x: positive ? cx + len + 4 : cx - len - 4, y: y + 31, "text-anchor": positive ? "start" : "end", class: "chart-value" }, signed(d.value)),
    );
  });
  const ay = data.length * ROW + 16;
  svg.append(svgEl("text", { x: 0, y: ay, class: "chart-axis" }, "← negative"), svgEl("text", { x: W, y: ay, "text-anchor": "end", class: "chart-axis" }, "positive →"));
  axisLabel(svg, height - 4, axis);
  return figure({
    title,
    caption: all.length > data.length ? `${caption ? `${caption} ` : ""}Showing the first ${data.length} of ${all.length}; the data table lists all ${all.length}.` : caption,
    svg,
    testid,
    table: {
      head: ["Item", valueHeader, ...extraCols.map((c) => c.header)],
      rows: all.map((d) => [d.label, signed(d.value), ...extraCols.map((c) => c.get(d))]),
    },
  });
}

/**
 * Confusion matrix as a labelled grid: counts plus row percentages (recall), shading is secondary.
 */
export function confusionTable({ title, labels, matrix, testid, caption }) {
  const rowTotals = matrix.map((r) => r.reduce((a, b) => a + b, 0));
  const head = h("tr", {}, h("td", { class: "corner" }, "Actual ↓ / Predicted →"), labels.map((l) => h("th", { scope: "col" }, `Predicted ${l}`)), h("th", { scope: "col" }, "Row total"));
  const body = matrix.map((row, i) =>
    h(
      "tr",
      {},
      h("th", { scope: "row" }, `Actual ${labels[i]}`),
      row.map((v, j) => {
        const share = rowTotals[i] ? v / rowTotals[i] : 0;
        return h(
          "td",
          { class: `cm-cell${i === j ? " cm-diag" : ""}`, style: `background-color: rgba(31,111,139,${(share * 0.55).toFixed(2)})` },
          h("span", { class: "cm-count" }, fmtInt(v)),
          h("span", { class: "cm-pct" }, `${(share * 100).toFixed(1)}%`),
        );
      }),
      h("td", { class: "cm-total" }, fmtInt(rowTotals[i])),
    ),
  );
  return h(
    "div",
    { class: "table-wrap cm", testid },
    h("table", { class: "confusion" }, h("caption", {}, title, caption ? h("span", { class: "chart-caption" }, ` ${caption}`) : null), h("thead", {}, head), h("tbody", {}, body)),
  );
}

/**
 * Architecture diagram (doc 07): build stage on Netlify, then static files, then browser runtime.
 * Vertical so it stays legible at 360 px. A text list in <details> is the accessible equivalent.
 */
export function architectureDiagram() {
  const width = 360;
  const boxes = [
    { y: 28, h: 150, title: "Netlify BUILD (Python 3.12 + Node)", fill: "#eef5f8", items: ["1 Sample 515K hotel reviews (3 cities)", "2 NLTK: frequencies, collocations, VADER", "3 spaCy: NER + EntityRuler, lemmas, parses", "4 MarianMT pre-translates the phrasebook", "5 Evaluation: BLEU, VADER, masking ablation", "6 Download ONNX models + NLTK/Pyodide files"] },
    { y: 214, h: 46, title: "Static files on the same Netlify site", fill: "#f4f0f8", items: ["data/*.json, svg/*.svg, models/, pyodide/, ort/"] },
    { y: 296, h: 112, title: "RUNTIME in the visitor's browser", fill: "#fdf3e6", items: ["Web Worker 1: Pyodide + NLTK (tokenize, VADER)", "Web Worker 2: Transformers.js + OPUS-MT", "Page JS: entity masking, lemma lookup, search"] },
  ];
  const height = 436;
  const svg = svgRoot(height, "Architecture: build versus runtime", "Three stages. The Netlify build runs NLTK, spaCy and MarianMT and writes static files. Those files are served from the same site. In the browser, Pyodide with NLTK and Transformers.js with OPUS-MT run in web workers. No outside servers are called.");
  boxes.forEach((b) => {
    svg.append(svgEl("rect", { x: 2, y: b.y, width: width - 4, height: b.h, rx: 6, fill: b.fill, stroke: "#4a5360", "stroke-width": 1.2 }));
    svg.append(svgEl("text", { x: 12, y: b.y + 18, class: "chart-label diagram-title" }, b.title));
    b.items.forEach((t, i) => svg.append(svgEl("text", { x: 12, y: b.y + 38 + i * 18, class: "chart-label diagram-item" }, t)));
  });
  [[180, 212], [262, 294]].forEach(([y1, y2]) => {
    svg.append(svgEl("line", { x1: width / 2, x2: width / 2, y1, y2: y2 - 6, stroke: "#4a5360", "stroke-width": 2 }), svgEl("path", { d: `M${width / 2 - 6} ${y2 - 8} L${width / 2} ${y2} L${width / 2 + 6} ${y2 - 8} Z`, fill: "#4a5360" }));
  });
  svg.append(svgEl("text", { x: width / 2, y: 428, "text-anchor": "middle", class: "chart-axis" }, "No Netlify Functions, no outside servers at runtime"));
  const steps = h(
    "ol",
    {},
    h("li", {}, "Build: sample reviews, run NLTK and spaCy, translate the phrasebook with MarianMT, evaluate, download models."),
    h("li", {}, "Publish: everything becomes static files on the same Netlify site."),
    h("li", {}, "Runtime: the browser runs NLTK in Pyodide and OPUS-MT in Transformers.js, each in its own Web Worker."),
  );
  return h("figure", { class: "chart", testid: "architecture-diagram" }, h("figcaption", { class: "chart-title" }, "Architecture: build versus runtime"), svg, h("details", { class: "chart-data" }, h("summary", {}, "Show as text"), steps));
}
