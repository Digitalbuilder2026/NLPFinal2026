// Copies the synthetic schema examples into web/public/data/ so the UI can be developed and tested
// before the real build outputs exist. Writes nothing unless every existing target is absent or identical to a fixture; --force overrides.
// Run: npm --prefix web run fixtures   (docs: nodejs.org/api/fs.html)
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const examples = join(here, "..", "..", "schemas", "examples");
const out = join(here, "..", "public", "data");
const force = process.argv.includes("--force");

// Build the full list of fixture files first, then write only if every existing target is provably a fixture
// (absent, or identical in content to what this script would write). Anything else is treated as real build output.
const targets = new Map(); // absolute path -> normalized JSON string or raw text
const norm = (text) => {
  try {
    return JSON.stringify(JSON.parse(text));
  } catch {
    return text;
  }
};
const readEx = (name) => readFileSync(join(examples, `${name}.example.json`), "utf8");
for (const name of ["gazetteer", "phrasebook", "insights", "eval", "lemmas_en", "lemmas_es"]) {
  targets.set(join(out, `${name}.json`), readEx(name));
}
const es = JSON.parse(readEx("lemmas_es"));
for (const lang of ["it", "fr"]) {
  targets.set(join(out, `lemmas_${lang}.json`), JSON.stringify({ ...es, lang, model: `${lang}_core_news_sm-3.8.0` }));
}
// Placeholder parse diagrams p001..p005 (real ones come from spaCy displaCy at build time).
const phrases = JSON.parse(readEx("phrasebook")).entries;
for (let i = 1; i <= 5; i++) {
  const id = `p${String(i).padStart(3, "0")}`;
  const label = (phrases.find((p) => p.id === id)?.en ?? id).replace(/[<>&"]/g, "");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="90" viewBox="0 0 420 90"><rect width="420" height="90" fill="#f5f7f9" stroke="#c5ccd3"/><text x="12" y="34" font-family="sans-serif" font-size="14" fill="#1b1f24">Placeholder dependency parse (${id})</text><text x="12" y="62" font-family="sans-serif" font-size="13" fill="#4a5360">${label}</text></svg>\n`;
  targets.set(join(out, "svg", `${id}.svg`), svg);
}

if (!force) {
  const real = [];
  for (const [path, expected] of targets) {
    if (!existsSync(path)) continue;
    let current;
    try {
      current = readFileSync(path, "utf8");
    } catch {
      real.push(path); // unreadable: do not touch
      continue;
    }
    if (norm(current) !== norm(expected)) real.push(path);
  }
  if (real.length > 0) {
    console.log(`[copy-fixtures] ${real.length} existing file(s) in ${out} are not fixtures (e.g. ${real[0]}); writing nothing. Use --force to override.`);
    process.exit(0);
  }
}

mkdirSync(join(out, "svg"), { recursive: true });
for (const [path, content] of targets) writeFileSync(path, content);
console.log(`[copy-fixtures] wrote ${targets.size} fixture files to ${out}`);
