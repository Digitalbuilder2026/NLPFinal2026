// Lazy access to modules written by other experts (translator, entities, nlp-client, content/evaluation).
// import.meta.glob is lazy by default and simply yields nothing for files that do not exist yet,
// so the app builds and runs (with friendly messages) before those modules land.
// Docs: vite.dev/guide/features#glob-import
const loaders = import.meta.glob(["../translator.js", "../entities.js", "../nlp-client.js", "../content/evaluation.js"]);

const KEYS = {
  translator: "../translator.js",
  entities: "../entities.js",
  "nlp-client": "../nlp-client.js",
  evaluation: "../content/evaluation.js",
};

const loaded = new Map();

/** getModule("translator") -> module namespace, or null when the file is not built yet / fails to load. */
export function getModule(name) {
  if (!loaded.has(name)) {
    const load = loaders[KEYS[name]];
    loaded.set(
      name,
      load
        ? load().catch((err) => {
            console.error(`Failed to load ${name}`, err);
            loaded.delete(name);
            return null;
          })
        : Promise.resolve(null),
    );
  }
  return loaded.get(name);
}

export const NOT_BUILT = {
  translator: "The translation component is not built yet.",
  entities: "The entity-protection component is not built yet.",
  "nlp-client": "The NLTK (Pyodide) component is not built yet.",
  evaluation: "The method and credits text is not built yet.",
};
