// Copies the synthetic schema examples into web/public/data/ so the UI can be developed and tested
// before the real build outputs exist. Refuses to overwrite real build outputs unless --force.
// Run: npm --prefix web run fixtures   (docs: nodejs.org/api/fs.html)
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const examples = join(here, "..", "..", "schemas", "examples");
const out = join(here, "..", "public", "data");
const force = process.argv.includes("--force");

const insightsPath = join(out, "insights.json");
if (existsSync(insightsPath) && !force) {
  let revision = null;
  try {
    revision = JSON.parse(readFileSync(insightsPath, "utf8"))?.corpus?.revision ?? null;
  } catch {
    /* unreadable file: treat as not real */
  }
  if (revision !== null && revision !== "SYNTHETIC-EXAMPLE") {
    console.log(`[copy-fixtures] real build outputs found in ${out} (corpus.revision=${revision}); not overwriting. Use --force to override.`);
    process.exit(0);
  }
}

mkdirSync(join(out, "svg"), { recursive: true });
for (const name of ["gazetteer", "phrasebook", "insights", "eval", "lemmas_en", "lemmas_es"]) {
  copyFileSync(join(examples, `${name}.example.json`), join(out, `${name}.json`));
}

// Italian and French lexicons are derived from the Spanish example with the language label changed (fixtures only).
const es = JSON.parse(readFileSync(join(examples, "lemmas_es.example.json"), "utf8"));
for (const lang of ["it", "fr"]) {
  const derived = { ...es, lang, model: `${lang}_core_news_sm-3.8.0` };
  writeFileSync(join(out, `lemmas_${lang}.json`), JSON.stringify(derived));
}

// Placeholder parse diagrams p001..p005 (real ones come from spaCy displaCy at build time).
const phrases = JSON.parse(readFileSync(join(examples, "phrasebook.example.json"), "utf8")).entries;
for (let i = 1; i <= 5; i++) {
  const id = `p${String(i).padStart(3, "0")}`;
  const label = (phrases.find((p) => p.id === id)?.en ?? id).replace(/[<>&"]/g, "");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="90" viewBox="0 0 420 90"><rect width="420" height="90" fill="#f5f7f9" stroke="#c5ccd3"/><text x="12" y="34" font-family="sans-serif" font-size="14" fill="#1b1f24">Placeholder dependency parse (${id})</text><text x="12" y="62" font-family="sans-serif" font-size="13" fill="#4a5360">${label}</text></svg>\n`;
  writeFileSync(join(out, "svg", `${id}.svg`), svg);
}
console.log(`[copy-fixtures] wrote fixture data to ${out}`);
