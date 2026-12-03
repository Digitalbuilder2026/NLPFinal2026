# 05 — Netlify: What It Can and Cannot Run, and the Recommended Architecture

> **Note:** superseded by [07-all-netlify-exam-architecture.md](07-all-netlify-exam-architecture.md) as the chosen architecture. This doc remains the reference for Netlify capabilities and limits.

**Constraint:** the app **must** be deployed on Netlify (free plan). NLTK and spaCy are **Python** libraries. The core question is where Python can execute.

Sources checked Dec 2026: docs.netlify.com (Available software at build time, Functions get-started/configuration/billing, Edge Functions limits), the Netlify blog (configurable Python versions), pyodide.org package list (v314.0.8), and the Hugging Face Hub.

---

## 1. Build-time Python — ✅ YES

- The Netlify build image is **Ubuntu 24.04 (Noble)**. **Python 3.x is preinstalled**, and you can pick *any official Python version* via the `PYTHON_VERSION` env var, a `runtime.txt` or a `Pipfile`. **pip** and **Pipenv** are available.
- A `requirements.txt` in the base directory is installed automatically, or you can run `pip install` in the build command.
- Whatever the build writes into the publish directory is deployed as **static files**.
- **Python is gone after the build.** Nothing Python-based runs when a user visits the site.

**What this is good for:** run NLTK + spaCy over the review dataset during the build and emit `phrasebook.json`, `insights.json` and pre-rendered displacy SVGs. Keep the build fast: sample the data and use `sm` models. Builds count against free-plan build minutes/credits.

```toml
# netlify.toml (sketch)
[build]
  command = "pip install -r requirements.txt && python scripts/build_analytics.py && npm run build"
  publish = "dist"
  functions = "netlify/functions"
  environment = { PYTHON_VERSION = "3.12" }
```

## 2. Netlify Functions (serverless, runtime) — ⚠️ JS / TS / Go only

- Supported languages: **TypeScript, JavaScript (Node.js) and Go**. **Python is NOT a supported Functions runtime.** (Very old docs/tutorials mention Python via AWS Lambda. Current docs list only TS/JS/Go.)
- Limits (current docs): **1024 MB memory by default** (configurable up to 4 GB), **60-second synchronous execution limit (not configurable)**. **Background Functions** can run up to 15 minutes asynchronously (they return 202 immediately, so they are not useful for an interactive translate call). **Scheduled Functions** are limited to 30 s.
- The free plan is credit-based. Function invocations/compute consume credits, so keep calls light.

**What this is good for:** a thin **API gateway / proxy** in TypeScript:
- keeps the **Hugging Face token secret** (stored as a Netlify environment variable, never shipped to the browser);
- calls Hugging Face Inference Providers (translation) and our Python NLP Space;
- adds input validation, rate limiting, caching headers and CORS.

```ts
// netlify/functions/translate.mts (sketch)
import type { Config, Context } from "@netlify/functions";
const MODELS: Record<string,string> = {
  "en-es":"Helsinki-NLP/opus-mt-en-es","es-en":"Helsinki-NLP/opus-mt-es-en",
  "en-it":"Helsinki-NLP/opus-mt-en-it","it-en":"Helsinki-NLP/opus-mt-it-en",
  "en-fr":"Helsinki-NLP/opus-mt-en-fr","fr-en":"Helsinki-NLP/opus-mt-fr-en",
};
export default async (req: Request, _ctx: Context) => {
  const { text, pair } = await req.json();
  if (!MODELS[pair] || !text || text.length > 1000) return new Response("Bad request", { status: 400 });
  const r = await fetch(`https://router.huggingface.co/hf-inference/models/${MODELS[pair]}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${Netlify.env.get("HF_TOKEN")}`, "Content-Type": "application/json" },
    body: JSON.stringify({ inputs: text }),
  });
  return new Response(await r.text(), { status: r.status, headers: { "Content-Type": "application/json" } });
};
export const config: Config = { path: "/api/translate" };
```
> Verify the exact Inference Providers URL/SDK (`@huggingface/inference` `translation()` helper) at implementation time. The router endpoint scheme has changed over time.

## 3. Netlify Edge Functions — ⚠️ Deno (TS/JS + WebAssembly)
They run on Deno at the edge with small bundle and CPU limits. They cannot run Python or spaCy. They are not needed for this project.

## 4. Python in the browser with Pyodide — ✅ NLTK, ❌ spaCy (practically)

Pyodide is CPython compiled to WebAssembly. It is served as static files, so it is 100% Netlify-compatible.

| Package | Status in Pyodide 314.0.8 |
|---|---|
| **nltk** | ✅ **Official package** (`nltk 3.9.4`). `await pyodide.loadPackage("nltk")` |
| numpy, scikit-learn, regex, pandas | ✅ official |
| **spaCy** | ❌ **Not in the official list.** It depends on compiled Cython extensions (thinc, blis, cymem, preshed, murmurhash, srsly). The only known wasm build is the third-party `liu-nlp/spacy-pyodide` (spaCy 3.7.5, 2024 Pyodide ABI, Py 3.12). It is stale, would force an old Pyodide, and adds tens of MB of wheels plus ~12–15 MB per language model. |

Practical notes:
- The Pyodide runtime itself is a multi-MB download (a first-load cost on mobile data). Run it in a **Web Worker** so the UI doesn't freeze.
- NLTK data (`punkt_tab`, `vader_lexicon`, `stopwords`) must be served from your site and written into Pyodide's virtual filesystem. `nltk.download()` from inside the browser is unreliable.
- **Verdict:** Pyodide + NLTK is a good **offline/fallback** path for tokenize/VADER/stopwords. It **cannot** be the spaCy runtime.

## 5. In-browser translation (bonus) — ✅ Transformers.js
ONNX-quantized OPUS-MT models exist for **all six directions**: `Xenova/opus-mt-{en-es, es-en, en-it, it-en, en-fr, fr-en}`. They run in the browser with Transformers.js (WASM/WebGPU). Each model is tens of MB and is cached by the browser after the first load. This is the natural basis for an **offline Android** version later.

---

## Recommended architecture

**Hybrid: Netlify hosts everything user-facing; Python runtime NLP lives on a Hugging Face Space (we have HF Pro); Netlify's build runs Python for offline analytics.**

```
                         ┌──────────────────────── Netlify (free) ─────────────────────────┐
  Browser / Android  ──► │ Static site (Vite + vanilla/React, PWA manifest + service worker)│
  (text UI)              │   • phrasebook.json / insights.json / displacy SVGs  ◄─ built by │
                         │     Python (NLTK+spaCy) at BUILD time                           │
                         │ Netlify Functions (TypeScript)                                   │
                         │   /api/translate ──► HF Inference Providers (OPUS-MT, 6 models) │
                         │   /api/analyze   ──► HF Space (Python: NLTK + spaCy)            │
                         │   /api/pipeline  ──► analyze → mask entities → translate →      │
                         │                      unmask → VADER on English side             │
                         └──────────────────────────────────────────────────────────────────┘
                                                       │ HF_TOKEN (env var, secret)
                                                       ▼
                         ┌──────────── Hugging Face (Pro account) ─────────────┐
                         │ Space "nlp-api" (Docker + FastAPI, or Gradio)        │
                         │   loads en/es/it/fr *_sm spaCy models + NLTK data   │
                         │   POST /analyze {text, lang} → tokens, sentences,    │
                         │     VADER, entities, noun_chunks, lemmas, deps       │
                         │   (optional) MarianMT via transformers in-Space      │
                         │ Inference Providers: Helsinki-NLP/opus-mt-* (live on │
                         │   hf-inference provider; Pro includes monthly credits)│
                         └──────────────────────────────────────────────────────┘

  Fallback / offline mode (no network): Transformers.js OPUS-MT + Pyodide NLTK in a Web Worker
```

### Why this design
| Requirement | How it's met |
|---|---|
| Must deploy on Netlify | Site, API routes and build all live on Netlify. The public URL is `*.netlify.app` |
| Must use NLTK **and** spaCy | Both run (a) at Netlify build time for corpus analytics and (b) at request time in the HF Space |
| Python can't run in Netlify Functions | Functions are a TypeScript proxy only. Python runs on the HF Space |
| Free accounts | Netlify free + HF Space free CPU tier (Pro gives extra quota and features). The OPUS-MT models (~75M params each) are small and cheap |
| Secrets | The HF token is stored only in Netlify env vars, server-side |
| Future Android 17 | Same web UI as a PWA → TWA/Capacitor. Offline mode via Transformers.js |

### Alternatives considered
| Option | Verdict |
|---|---|
| **A. Pure static + Pyodide only** | ❌ spaCy unsupported; heavy first load on mobile |
| **B. Static + build-time Python only** (no runtime NLP) | ⚠️ Works for analytics, but user input can't be analyzed by spaCy at runtime. Too weak for a translator |
| **C. Netlify Functions in Python** | ❌ Not a supported runtime |
| **D. Port NLP to JS (compromise.js, wink-nlp, vader-sentiment npm)** | ⚠️ Possible, but then the app isn't using NLTK/spaCy, which defeats the course requirement |
| **E. Hybrid (recommended)** | ✅ |

### Risks and mitigations
| Risk | Mitigation |
|---|---|
| Free HF Space sleeps after inactivity → cold start of tens of seconds (spaCy model loading) | Ping `/health` from the UI on page load; show "warming up…"; load models once at startup. Pro allows upgraded/persistent hardware if needed |
| Netlify 60 s sync limit | OPUS-MT on short phrases takes ~1–3 s. Cap input length; translate per sentence |
| HF Inference Provider availability/model changes | Fallback order: Inference Providers → run MarianMT inside our own Space (`transformers`, CPU) → Transformers.js in browser |
| Credit usage on free Netlify plan | Cache phrasebook translations at build time (static JSON); debounce input; translate only on "Translate" click |
| CORS / exposing the Space directly | Call the Space only via Netlify Functions; optionally make the Space private and pass the HF token |

### Path to Android 17
1. Make the Netlify site an installable **PWA** (manifest, service worker, offline cache of phrasebook JSON).
2. Package it with **Bubblewrap/TWA** (lightweight, uses Chrome) or **Capacitor** (WebView + native plugins). Either can be published to Google Play.
3. For offline translation, switch to on-device Transformers.js models. Later, a native port could use ONNX Runtime Mobile with the same `Xenova/opus-mt-*` ONNX files.
4. Re-check model/dataset licenses before any commercial release (see [03](03-spacy.md), [04](04-dataset.md)).

### Suggested repo layout (for the agent team)
```
/docs                  ← this research
/web                   ← Vite frontend (UI, PWA), publish → web/dist
/netlify/functions     ← translate.mts, analyze.mts, pipeline.mts
/scripts               ← build_analytics.py (NLTK + spaCy over sampled reviews)
/space                 ← HF Space: app.py (FastAPI), requirements.txt, Dockerfile
requirements.txt       ← build-time Python deps (nltk, spacy, pandas, pyarrow, model wheels)
netlify.toml
```
