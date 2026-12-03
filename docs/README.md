# Research Docs — Traveler Translator (NLTK + spaCy, deployed on Netlify)

Context pack for the agent team that will build the NLP final project. Research date: **December 2026**.

## The app in one paragraph
A text-based translator for English-speaking tourists going to Spanish-, Italian- and French-speaking countries: **EN↔ES, EN↔IT, EN↔FR** (six directions). A neural MT model (OPUS-MT) does the translation. **NLTK and spaCy form the language-understanding layer around it.** They split and check input, flag rude tone, protect names of places/hotels from being translated, explain words (lemmas, grammar), and mine a data-driven traveler phrasebook from real hotel reviews. Prototype on **Netlify**, later packaged for **Android 17**. No speech.

## Index
| # | File | Topic |
|---|---|---|
| 01 | [01-use-case-overview.md](01-use-case-overview.md) | Product, pipeline, and which library does what |
| 02 | [02-nltk.md](02-nltk.md) | NLTK: tokenizing, stopwords, VADER sentiment, frequency & collocations |
| 03 | [03-spacy.md](03-spacy.md) | spaCy: named entities, noun chunks, lemmas, dependency parsing; models & licenses |
| 04 | [04-dataset.md](04-dataset.md) | Free public review dataset(s) + translation evaluation sets |
| 05 | [05-netlify-architecture.md](05-netlify-architecture.md) | What Netlify can/can't run (build Python, Functions, Pyodide) + **recommended architecture** |
| 06 | [06-translation-models.md](06-translation-models.md) | Translation models (OPUS-MT) and how to evaluate them |

## Key decisions (TL;DR)
1. **NLTK's job:** sentence/word tokenization (`punkt_tab`), stopword lists (EN/ES/IT/FR), **VADER** tone check (English only; pivot through the translation for ES/IT/FR), `FreqDist` + **collocations** to build the phrasebook, and BLEU for evaluation.
2. **spaCy's job:** **NER-based entity protection** during translation, **noun chunks** for key-phrase highlighting, **lemmas** (all 4 languages) for lookup and a "word breakdown" panel, and **dependency parsing** for question/imperative detection, polite variants and clause splitting. Use the `*_sm` models: `en_core_web_sm`, `es_core_news_sm`, `it_core_news_sm`, `fr_core_news_sm`.
3. **Dataset:** **515K Hotel Reviews Data in Europe** (`Dricz/515k-Hotel-Reviews-In-Europe` on HF; Kaggle original). It covers **Barcelona, Milan and Paris** and has natural English text with positive/negative fields and scores. Secondary: `argilla/tripadvisor-hotel-reviews` (CC BY-NC; text is pre-cleaned and lowercased). Evaluate MT with Tatoeba/FLORES.
4. **Netlify reality check:**
   - Build-time Python ✅ (any version via `PYTHON_VERSION`; pip available).
   - Netlify Functions = **TypeScript/JavaScript/Go only** ❌ Python. Limits: 1 GB default memory, 60 s sync limit.
   - Pyodide in the browser: **NLTK ✅ official**, **spaCy ❌ not officially supported**.
5. **Architecture (recommended):** Netlify static frontend + **TypeScript Netlify Functions as a secure proxy** → **Hugging Face** (Inference Providers for OPUS-MT, plus a **Python HF Space** running NLTK + spaCy at runtime). Python also runs at **Netlify build time** to precompute phrasebook/insights JSON. Offline/Android fallback: Transformers.js (`Xenova/opus-mt-*`) + Pyodide-NLTK.

## Team accounts and how they're used
| Account | Used for |
|---|---|
| GitHub (personal) | Repo `NLPFinal2026`; Netlify deploys from it on push to `main` |
| Hugging Face **Pro** | HF Space (Python NLP API), Inference Providers credits for OPUS-MT, dataset downloads |
| Netlify (free) | Static hosting, build-time Python, Functions (TS proxy), env var `HF_TOKEN` |

## Open questions for the build team
- Confirm Italian `noun_chunks` support in the installed spaCy version (fallback: a `Matcher` pattern).
- Confirm OPUS-MT passes entity placeholders (`XENT0X`) through unchanged; otherwise switch to highlight-only mode.
- Measure HF Space cold-start time; decide whether a warm-up ping is enough.
- Re-verify current Netlify free-plan credit allowances and HF Pro inference credits before load testing.
- Android packaging choice (TWA vs Capacitor) is deferred.
