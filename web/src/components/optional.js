// Lazy access to the modules written by other experts (translator, entities, nlp-client, content/evaluation).
// W3b: the files now exist, so these are plain dynamic import() calls. Vite splits each into its own chunk
// and fetches it only on first use, which keeps the main bundle small (the Pyodide client and the
// Transformers.js worker are not loaded until the Translate page needs them).
// If a chunk fails to load (network error), getModule returns null and the page shows a friendly message.
// Docs: https://vite.dev/guide/features#dynamic-import
const loaders = {
  translator: () => import("../translator.js"),
  entities: () => import("../entities.js"),
  "nlp-client": () => import("../nlp-client.js"),
  evaluation: () => import("../content/evaluation.js"),
};

const loaded = new Map();

/** getModule("translator") -> module namespace, or null when it fails to load. */
export function getModule(name) {
  if (!loaded.has(name)) {
    loaded.set(
      name,
      loaders[name]().catch((err) => {
        console.error(`Failed to load ${name}`, err);
        loaded.delete(name);
        return null;
      }),
    );
  }
  return loaded.get(name);
}

export const NOT_BUILT = {
  translator: "The translation component could not be loaded. Reload the page and try again.",
  entities: "The entity-protection component could not be loaded.",
  "nlp-client": "The NLTK (Pyodide) component could not be loaded. A simple sentence splitter is used instead.",
  evaluation: "The method and credits text could not be loaded.",
};
