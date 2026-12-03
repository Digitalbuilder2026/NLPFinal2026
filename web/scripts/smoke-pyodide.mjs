// Node smoke test: proves the self-hosted set in web/public/pyodide + nltk_data.zip is complete and offline-capable.
// Usage: node web/scripts/smoke-pyodide.mjs   (exit code != 0 on failure)
// Docs: https://pyodide.org/en/stable/usage/index.html#node-js
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const indexURL = path.join(web, "public", "pyodide") + path.sep;
const zipPath = path.join(web, "public", "nltk_data", "nltk_data.zip");
const rtPath = path.join(web, "src", "py", "nlp_runtime.py");
const t0 = performance.now();
const lap = (n) => console.log(`[smoke] ${n}: ${Math.round(performance.now() - t0)} ms`);

try {
  const { loadPyodide } = await import(pathToFileURL(path.join(indexURL, "pyodide.mjs")).href);
  const py = await loadPyodide({ indexURL });
  lap("loadPyodide");
  await py.loadPackage("nltk");
  lap("loadPackage(nltk)");
  const zip = new Uint8Array(readFileSync(zipPath)); // plain Uint8Array: Node Buffer is rejected by unpackArchive
  py.FS.mkdirTree("/nltk_data");
  py.unpackArchive(zip, "zip", { extractDir: "/nltk_data" });
  lap("unpack nltk_data.zip");
  const src = existsSync(rtPath) ? readFileSync(rtPath, "utf8") : `
import nltk, json
nltk.data.path.insert(0, "/nltk_data")
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.sentiment.vader import SentimentIntensityAnalyzer
def setup(d="/nltk_data"): return {"ready": True}
def analyze_json(t, l):
    return json.dumps({"sentences": [word_tokenize(s) for s in sent_tokenize(t)], "vader": SentimentIntensityAnalyzer().polarity_scores(t)})
`;
  py.runPython(src);
  console.log("[smoke] setup:", py.globals.get("setup")("/nltk_data").toJs?.() ?? "ok");
  lap("runtime setup");
  const out = py.globals.get("analyze_json")("Where is the train station? The room was dirty.", "en");
  console.log(JSON.stringify(JSON.parse(out)).slice(0, 700));
  const es = JSON.parse(py.globals.get("analyze_json")("¿Dónde está la estación? Gracias.", "es"));
  if (es.sentences.length !== 2) throw new Error("Spanish sentence split failed");
  lap("analyze x2 (total)");
  console.log("[smoke] OK");
} catch (e) {
  console.error("[smoke] FAILED:", e);
  process.exit(1);
}
