// Vite config. Docs: https://vite.dev/config/
import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  root,
  publicDir: "public", // served at / unhashed; build outputs (data, models, pyodide, nltk_data, ort) live here
  build: { outDir: "dist", target: "es2022", emptyOutDir: true },
  worker: { format: "es" },
  optimizeDeps: { exclude: ["@huggingface/transformers"] },
  server: { host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
