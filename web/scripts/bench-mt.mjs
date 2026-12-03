// Warm-translation benchmark in Node (onnxruntime-node, same q8 files as the browser). Owner: mt-engineer.
// Usage: node scripts/bench-mt.mjs [beams,beams,...]   (default "4,2,1")
// Node is faster than 1-thread browser WASM; treat results as a lower bound (see knowledge note).
import { pipeline, env } from "@huggingface/transformers";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
env.allowRemoteModels = false;
env.localModelPath = join(dirname(fileURLToPath(import.meta.url)), "..", "public", "models") + "/";
const beamsList = (process.argv[2] ?? "4,2,1").split(",").map(Number);
const SHORT = {
  en: "Where is the nearest train station, please?",
  es: "¿Dónde está la estación de tren más cercana, por favor?",
  it: "Dov'è la stazione ferroviaria più vicina, per favore?",
  fr: "Où est la gare la plus proche, s'il vous plaît ?",
};
const LONG = {
  en: "We arrived late at the hotel and the receptionist told us that our room was not ready yet, so we left our luggage at the desk and walked to the Sagrada Familia, which was crowded but absolutely beautiful, before coming back to find the air conditioning broken.",
  es: "Llegamos tarde al hotel y la recepcionista nos dijo que nuestra habitación todavía no estaba lista, así que dejamos el equipaje en recepción y fuimos a pie a la Sagrada Familia, que estaba llena de gente pero era preciosa, antes de volver y encontrar el aire acondicionado estropeado.",
  it: "Siamo arrivati tardi in albergo e la receptionist ci ha detto che la nostra camera non era ancora pronta, così abbiamo lasciato i bagagli alla reception e siamo andati a piedi al Duomo, che era affollato ma bellissimo, prima di tornare e trovare l'aria condizionata rotta.",
  fr: "Nous sommes arrivés tard à l'hôtel et la réceptionniste nous a dit que notre chambre n'était pas encore prête, alors nous avons laissé nos valises à la réception et marché jusqu'à la tour Eiffel, qui était bondée mais magnifique, avant de rentrer et de trouver la climatisation en panne.",
};
const dirs = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"];
console.log("direction | input | beams | warm median ms (3 runs) | out tokens-ish chars");
for (const d of dirs) {
  const src = d.split("-")[0];
  const t = await pipeline("translation", `Xenova/opus-mt-${d}`, { dtype: "q8", device: "cpu" });
  await t(SHORT[src], { num_beams: 1, max_new_tokens: 16 }); // warm-up
  for (const [label, text] of [["short", SHORT[src]], ["long", LONG[src]]]) {
    for (const nb of beamsList) {
      const ts = [];
      let out = "";
      for (let i = 0; i < 3; i++) {
        const t0 = performance.now();
        [{ translation_text: out }] = await t(text, { num_beams: nb, max_new_tokens: 256 });
        ts.push(performance.now() - t0);
      }
      ts.sort((a, b) => a - b);
      console.log(`${d} | ${label} (${text.length} ch) | ${nb} | ${Math.round(ts[1])} | ${out.length}`);
    }
  }
  await t.dispose?.();
}
