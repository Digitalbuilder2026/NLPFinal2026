# Research Docs — Traveler Translator (NLTK + spaCy, deployed on Netlify)

Context pack for the agent team that will build the NLP final project. Research date: **December 2026**.

## The app in one paragraph
A text-based translator for English-speaking tourists going to Spanish-, Italian- and French-speaking countries: **EN↔ES, EN↔IT, EN↔FR** (six directions). A neural MT model (OPUS-MT) does the translation. **NLTK and spaCy form the language-understanding layer around it.** They split and check input, flag rude tone, protect names of places/hotels from being translated, explain words (lemmas, grammar), and mine a data-driven traveler phrasebook from real hotel reviews. Deployed **entirely on Netlify** (no outside runtime servers). No speech. Android is **out of scope** for the exam.

> **Chosen architecture: [07-all-netlify-exam-architecture.md](07-all-netlify-exam-architecture.md).** Docs 01–06 are background research. Where they mention Hugging Face Spaces, Netlify Functions proxies or Android, doc 07 takes precedence.

## Index
| # | File | Topic |
|---|---|---|
| 01 | [01-use-case-overview.md](01-use-case-overview.md) | Product, pipeline, and which library does what |
| 02 | [02-nltk.md](02-nltk.md) | NLTK: tokenizing, stopwords, VADER sentiment, frequency & collocations |
| 03 | [03-spacy.md](03-spacy.md) | spaCy: named entities, noun chunks, lemmas, dependency parsing; models & licenses |
| 04 | [04-dataset.md](04-dataset.md) | Free public review dataset(s) + translation evaluation sets |
| 05 | [05-netlify-architecture.md](05-netlify-architecture.md) | What Netlify can/can't run (build Python, Functions, Pyodide) + **recommended architecture** |
| 06 | [06-translation-models.md](06-translation-models.md) | Translation models (OPUS-MT) and how to evaluate them |
| **07** | [**07-all-netlify-exam-architecture.md**](07-all-netlify-exam-architecture.md) | **FINAL architecture:** all-Netlify, exam scope (no Android). Build-time spaCy, runtime NLTK (Pyodide), in-browser translation (Transformers.js) |
| — | [expert-roster.md](expert-roster.md) | **Agent team:** 11 expert agents (incl. Orchestrator, Meta, NLTK, spaCy), one-line jobs, and the shared-skills matrix |
| — | [agent-brains.md](agent-brains.md) | Agent personas, personalities, models (opus/sonnet), skill wiring and knowledge packs. Agents live in `.claude/agents/`, skills in `.claude/skills/`, notes in `knowledge/`; see the root `CLAUDE.md` |

## Key decisions (TL;DR)
1. **NLTK's job:** sentence/word tokenization (`punkt_tab`), stopword lists (EN/ES/IT/FR), **VADER** tone check (English only; pivot through the translation for ES/IT/FR), `FreqDist` + **collocations** to build the phrasebook, and BLEU for evaluation.
2. **spaCy's job:** **NER-based entity protection** during translation, **noun chunks** for key-phrase highlighting, **lemmas** (all 4 languages) for lookup and a "word breakdown" panel, and **dependency parsing** for question/imperative detection, polite variants and clause splitting. Use the `*_sm` models: `en_core_web_sm`, `es_core_news_sm`, `it_core_news_sm`, `fr_core_news_sm`.
3. **Dataset:** **515K Hotel Reviews Data in Europe** (`Dricz/515k-Hotel-Reviews-In-Europe` on HF; Kaggle original). It covers **Barcelona, Milan and Paris** and has natural English text with positive/negative fields and scores. Secondary: `argilla/tripadvisor-hotel-reviews` (CC BY-NC; text is pre-cleaned and lowercased). Evaluate MT with Tatoeba/FLORES.
4. **Netlify reality check:**
   - Build-time Python ✅ (any version via `PYTHON_VERSION`; pip available).
   - Netlify Functions = **TypeScript/JavaScript/Go only** ❌ Python. Limits: 1 GB default memory, 60 s sync limit.
   - Pyodide in the browser: **NLTK ✅ official**, **spaCy ❌ not officially supported**.
5. **Architecture (FINAL, doc 07):** **All-Netlify.** spaCy + NLTK run at **build time** and export JSON (gazetteer, lemmas, phrasebook, insights, evaluation). At **runtime** NLTK runs in the browser via **Pyodide** and translation runs in the browser via **Transformers.js** with OPUS-MT ONNX models served from the Netlify site. No Functions, no API keys, no outside servers.
6. *(Superseded)* **Earlier hybrid option (doc 05):** Netlify static frontend + **TypeScript Netlify Functions as a secure proxy** → **Hugging Face** (Inference Providers for OPUS-MT, plus a **Python HF Space** running NLTK + spaCy at runtime). Python also runs at **Netlify build time** to precompute phrasebook/insights JSON. Offline/Android fallback: Transformers.js (`Xenova/opus-mt-*`) + Pyodide-NLTK.

## Team accounts and how they're used
| Account | Used for |
|---|---|
| GitHub (personal) | Repo `NLPFinal2026`; Netlify deploys from it on push to `main` |
| Netlify (free) | **Everything at runtime:** static hosting of the app, data JSON, NLTK data and ONNX models; build-time Python (NLTK + spaCy) |
| Hugging Face **Pro** | **Build-time downloads only** (dataset, `Xenova/opus-mt-*` models, MarianMT for phrasebook pre-translation). Not called by the live site |

## Open questions for the build team
- Confirm Netlify accepts the ONNX model files (size/deploy limits) and that Transformers.js loads them from `/models/`.
- Confirm the full build (spaCy over the sample + phrasebook MT + downloads) fits in Netlify's build timeout.
- Confirm OPUS-MT passes entity placeholders (`XENT0X`) through unchanged; otherwise switch to highlight-only mode.
- Confirm Italian `noun_chunks` support in the installed spaCy version (fallback: a `Matcher` pattern).
- Re-verify current Netlify free-plan build minutes/bandwidth allowances.
