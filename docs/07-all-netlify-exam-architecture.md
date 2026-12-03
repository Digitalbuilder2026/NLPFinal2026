# 07 — Final Architecture: All-Netlify, Exam Scope (No Android)

> **Status: CHOSEN ARCHITECTURE.** This doc **supersedes** the hybrid (Hugging Face Space) recommendation in [05-netlify-architecture.md](05-netlify-architecture.md). Doc 05 is still the reference for *what Netlify can and cannot run*. Android/mobile packaging is **out of scope**.

## Constraints
- **Everything runs on Netlify.** No outside runtime servers: no Hugging Face Space, no Inference API, no third-party API calls from the live site.
- Must visibly use **both NLTK and spaCy**.
- Six translation directions: EN↔ES, EN↔IT, EN↔FR. Text only, no speech.
- Audience: graders and classmates on **laptop/desktop browsers**. Offline support and mobile limits are not required.

## Core idea
**spaCy at build time, NLTK at runtime, translation in the browser.**

- Netlify's build image runs Python, so spaCy and NLTK do all the heavy corpus work during the build and export JSON/SVG files.
- Netlify Functions cannot run Python, and spaCy is not an official Pyodide package (see doc 05). The live site therefore uses:
  - **NLTK** inside **Pyodide** (official package) in a Web Worker;
  - **Transformers.js** with ONNX **OPUS-MT** models served from our own Netlify site;
  - plain JS for lookups into the spaCy-generated data files.

## Architecture

```
┌──────────────────────────────── Netlify ─────────────────────────────────┐
│ BUILD  (Python 3.12 via PYTHON_VERSION, then Node for Vite)              │
│  1. Fetch + sample reviews (515K Hotel Reviews Europe; Barcelona/Milan/  │
│     Paris, ~3k reviews per city)                                          │
│  2. NLTK: FreqDist, bigram/trigram collocations, stopwords,              │
│     VADER vs. Positive_/Negative_Review + Reviewer_Score                  │
│  3. spaCy (en/es/it/fr *_sm):                                             │
│       NER over corpus + landmark list   → data/gazetteer.json             │
│       lemmas for phrasebook + top vocab → data/lemmas_{en,es,it,fr}.json  │
│       noun chunks + parses for phrasebook → data/phrasebook.json          │
│       displacy SVGs                     → data/svg/*.svg                  │
│  4. Phrasebook pre-translation with MarianMT (transformers, CPU)          │
│  5. Evaluation: NLTK corpus_bleu on Tatoeba pairs; VADER accuracy;       │
│     MT with vs. without entity masking  → data/eval.json                  │
│  6. Download Xenova/opus-mt-* ONNX files → web/public/models/             │
│  7. Vite build → web/dist (publish dir)                                   │
├───────────────────────────────────────────────────────────────────────────┤
│ RUNTIME  (static files only; all computation in the visitor's browser)   │
│  • Transformers.js translation, model lazy-loaded per selected pair,      │
│    env.localModelPath = "/models/", env.allowRemoteModels = false         │
│  • Pyodide + NLTK Web Worker: sent/word tokenize, VADER, stopwords        │
│  • JS: gazetteer entity masking/unmasking, lemma lookup, phrasebook search│
│  • NO Netlify Functions required                                          │
└───────────────────────────────────────────────────────────────────────────┘
```

> Build steps 1, 4 and 6 download data and models from the Hugging Face Hub **during the build only**. The deployed site never calls an outside server.

## Runtime request flow (Translate page)
1. User picks a direction and types text.
2. **NLTK worker:** `sent_tokenize` (language-aware) → sentences; `word_tokenize` → tokens; if the source is English, VADER → tone warning when `compound <= -0.5`.
3. **Entity masking (spaCy-derived):** longest-match lookup of the text against `gazetteer.json`. Matched names become placeholders (`XENT0X`…).
4. **Transformers.js:** translate sentence by sentence with the selected OPUS-MT model.
5. Restore the placeholders. For ES/IT/FR → EN, run VADER on the **English output** (pivot).
6. **Analysis panel:** sentences, tokens, VADER scores, highlighted protected entities, and a word breakdown (lemma/POS from `lemmas_*.json`; unknown words are marked "not in lexicon").
7. If the input matches a phrasebook entry by lemma, show the pre-computed translation and the spaCy parse SVG.

## Pages
| Page | Content | Library shown |
|---|---|---|
| **Translate** | 6 directions, analysis panel, tone warning, entity highlighting | NLTK (live), spaCy data, OPUS-MT |
| **Phrasebook** | Collocation-mined traveler phrases, pre-translated, lemma search, category filters (hotel, food, transport, problems) | NLTK collocations, spaCy lemmas/noun chunks |
| **Insights** | Per-city top phrases, complaint vs. praise phrases (VADER), most-mentioned landmarks (NER), aspect pairs (`amod`: "dirty bathroom") | Both |
| **Evaluation & How it works** | BLEU per direction, VADER confusion matrix vs. review labels, entity-masking ablation, architecture diagram, credits/licenses | Both + MT |

## Build-time outputs (contract between the build team and the frontend team)
| File | Shape (sketch) |
|---|---|
| `data/gazetteer.json` | `{"entries":[{"text":"La Rambla","label":"LOC","city":"Barcelona","count":412}, ...]}` |
| `data/lemmas_{lang}.json` | `{"booked":{"lemma":"book","pos":"VERB"}, ...}` |
| `data/phrasebook.json` | `[{"id":"p001","en":"Where is the train station?","lemmas":["where","be","train","station"],"category":"transport","translations":{"es":"…","it":"…","fr":"…"},"svg":"svg/p001.svg","source":"collocation:train station"}]` |
| `data/insights.json` | `{"Barcelona":{"top_bigrams":[...],"neg_phrases":[...],"pos_phrases":[...],"entities":[...],"aspects":[...]}, ...}` |
| `data/eval.json` | `{"bleu":{"en-es":..,...},"vader":{"accuracy":..,"confusion":[[..]]},"masking_ablation":{...}}` |
| `nltk_data/` | `tokenizers/punkt_tab`, `sentiment/vader_lexicon.zip`, `corpora/stopwords`, served statically for Pyodide |
| `models/Xenova/opus-mt-*/` | ONNX + tokenizer files for the 6 directions |

## Repo layout
```
/docs                      research + this architecture
/scripts/build_nlp.py      steps 1–3, 5  → web/public/data/
/scripts/translate_phrasebook.py  step 4
/scripts/fetch_assets.py   step 6 + NLTK data → web/public/models/, web/public/nltk_data/
/web                       Vite app (vanilla JS or React)
  /src/nlp-worker.js       Pyodide + NLTK Web Worker
  /src/translator.js       Transformers.js wrapper (local models only)
  /src/entities.js         gazetteer masking/unmasking
requirements.txt           nltk, spacy, pandas, pyarrow, transformers, sentencepiece,
                           torch (CPU), huggingface_hub, spaCy *_sm model wheels
netlify.toml
```

```toml
# netlify.toml (sketch)
[build]
  command = """
    pip install -r requirements.txt &&
    python scripts/build_nlp.py &&
    python scripts/translate_phrasebook.py &&
    python scripts/fetch_assets.py &&
    npm --prefix web ci && npm --prefix web run build
  """
  publish = "web/dist"
  environment = { PYTHON_VERSION = "3.12", NODE_VERSION = "20" }

[[headers]]
  for = "/models/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
```

## What was removed from the earlier designs
- Hugging Face Space / Inference Providers (outside servers).
- Netlify Functions as an API proxy. No secrets exist, so no proxy is needed.
- PWA, service worker, offline language packs, TWA/Capacitor (Android).
- Commercial-license concerns. Class use is fine; list licenses on the Evaluation page.

## Risks to verify first (spike these in week 1)
| Risk | Check | Fallback |
|---|---|---|
| Netlify file-size/deploy limits for ONNX models (tens of MB each) | Deploy one model pair and load it from `/models/` | Use quantized-only files; reduce to the pairs that fit; split large files if needed |
| Build timeout (spaCy over corpus + MarianMT phrasebook + downloads) | Time a full build | Smaller sample; cache via `netlify-plugin-cache`; commit pre-generated JSON as a last resort (still produced by our Python scripts) |
| OPUS-MT alters placeholders like `XENT0X` | Test 20 sentences per direction | Highlight-only mode (no masking) |
| Slow first translation (model + Pyodide load) | Measure on a typical laptop | Loading indicator; warm up the selected pair on page load |
| Gazetteer misses names not seen in the corpus | Report coverage in the evaluation | Add a hand-made landmark list; **stretch:** experimental live spaCy (`en_core_web_sm` via unofficial `liu-nlp/spacy-pyodide` wheels on an older Pyodide) |

## Definition of done
1. Public `*.netlify.app` URL. All 4 pages work in current Chrome/Firefox/Edge.
2. All 6 directions translate in the browser with no requests to non-Netlify hosts (verify in DevTools → Network).
3. NLTK runs live (tokenize + VADER) and spaCy outputs are visible (entities, lemmas, parse SVGs, insights).
4. The Evaluation page shows BLEU, VADER accuracy and the entity-masking ablation.
5. A one-command build reproduces everything from the repo.
