# Expert Roster — Agent Team for the All-Netlify Traveler Translator

**Binding decision:** everything runs on Netlify, with no outside servers. The architecture is [07 — Final Architecture: All-Netlify, Exam Scope (No Android)](07-all-netlify-exam-architecture.md).

Roles are limited to what this stack actually needs:
- a **static site** (Vite + JS, Transformers.js);
- a **Python build step** on Netlify (NLTK + spaCy + MarianMT pre-translation + evaluation);
- **Pyodide** in the browser (NLTK at runtime).

There are no backend/API, database, DevOps-cluster, mobile or security-server roles, because none of those exist in this design.

---

## 1. The roster (11 agents)

| # | Agent (ID) | One-line job description |
|---|---|---|
| 1 | **Orchestrator** (`ORC`) | Breaks doc 07 into tasks, assigns them to agents, enforces the data contracts and the "no outside servers" rule, sequences work, and merges results into `main`. |
| 2 | **Meta Agent** (`META`) | Designs, prompts and continuously improves the other agents (role definitions, context packs, handoff templates). Audits their output quality and adjusts the roster when gaps appear. |
| 3 | **NLTK Expert** (`NLTK`) | Owns every NLTK feature: tokenization, stopwords, VADER, FreqDist/collocations, BLEU, at build time **and** in the Pyodide runtime. |
| 4 | **spaCy Expert** (`SPACY`) | Owns every spaCy feature at build time (NER → gazetteer, lemmas, noun chunks, dependency parses, displacy SVGs) for EN/ES/IT/FR. |
| 5 | **Corpus & Data Engineer** (`DATA`) | Acquires, samples, cleans and documents the review dataset and Tatoeba evaluation pairs. Owns the JSON data contracts and dataset licensing/attribution. |
| 6 | **Translation (MT) Engineer** (`MT`) | Makes all six OPUS-MT directions work: MarianMT phrasebook pre-translation at build time, Transformers.js in-browser inference from `/models/`, and entity-masking integration. |
| 7 | **Pyodide & Browser Runtime Engineer** (`PYO`) | Runs NLTK in a Pyodide Web Worker: loading, serving `nltk_data` into the virtual filesystem, the worker message API, and performance/memory in the browser. |
| 8 | **Frontend & UX Engineer** (`FE`) | Builds the four pages (Translate, Phrasebook, Insights, Evaluation & How it works) in Vite, including charts, loading states and accessible, responsive layout. |
| 9 | **Netlify Build & Deploy Engineer** (`BUILD`) | Owns `netlify.toml`, the Python-then-Node build pipeline, build caching, build time and file-size limits, headers, deploy previews and the production deploy. |
| 10 | **QA & Test Engineer** (`QA`) | Writes and runs pytest for build scripts, Playwright end-to-end tests for the four pages, the "no non-Netlify network requests" check and cross-browser smoke tests. |
| 11 | **Evaluation & Report Analyst** (`EVAL`) | Designs and runs the experiments (BLEU per direction, VADER vs. review labels, entity-masking ablation) and writes the exam report, methodology and credits/licenses section. |

### Who reports to whom
```
                    ┌──────────── META (improves agents; reports to project lead) ────────────┐
Project lead (you) ─┤                                                                          │
                    └──── ORC (assigns, sequences, merges) ────────────────────────────────────┘
                              │
     ┌──────────┬─────────┬───┴─────┬─────────┬─────────┬─────────┬─────────┬─────────┐
    NLTK      SPACY      DATA       MT       PYO        FE      BUILD       QA       EVAL
```

### What each agent owns (files from doc 07)
| Agent | Primary deliverables |
|---|---|
| ORC | Task board, milestone plan, merge/PR decisions, final "definition of done" sign-off |
| META | `/.claude/agents/*.md` (or equivalent) role prompts, handoff templates, agent-quality audit notes |
| NLTK | NLTK parts of `scripts/build_nlp.py` (collocations, VADER, stopwords, BLEU), NLTK calls inside `web/src/nlp-worker.js` |
| SPACY | spaCy parts of `scripts/build_nlp.py` → `gazetteer.json`, `lemmas_{lang}.json`, phrasebook parses, `svg/*.svg` |
| DATA | Sampling/cleaning code, `phrasebook.json` and `insights.json` schemas, dataset cards and attribution |
| MT | `scripts/translate_phrasebook.py`, the model list in `scripts/fetch_assets.py`, `web/src/translator.js`, `web/src/entities.js` (with SPACY) |
| PYO | `web/src/nlp-worker.js` (runtime and loading), the `nltk_data` part of `fetch_assets.py` |
| FE | `/web` app: pages, components, charts, styles |
| BUILD | `netlify.toml`, `requirements.txt`, `web/package.json` scripts, cache plugin config, headers |
| QA | `/tests` (pytest), `/web/e2e` (Playwright), CI test command, bug reports |
| EVAL | `eval.json` experiment design, Evaluation page copy, final report (`/report`) |

---

## 2. Skills catalog, and which agents share each skill

Legend: **●** = primary owner (accountable), **○** = needs working competence (contributes or reviews).

### A. NLP and language skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | NLTK tokenization (`punkt_tab`, `word_tokenize`, `TweetTokenizer`) in EN/ES/IT/FR | | | ● | | ○ | ○ | ○ | | | | |
| A2 | NLTK stopwords and text normalization | | | ● | ○ | ○ | | | | | | |
| A3 | VADER sentiment (thresholds, English-only pivot design) | | | ● | | | | ○ | | | | ○ |
| A4 | Frequency distributions, n-grams, collocation measures (PMI, likelihood ratio) | | | ● | | ○ | | | | | | ○ |
| A5 | spaCy pipelines and `nlp.pipe` batching for `*_sm` models in 4 languages | | | | ● | ○ | | | | ○ | | |
| A6 | Named entity recognition and gazetteer/EntityRuler construction | | | | ● | ○ | ○ | | | | | ○ |
| A7 | Lemmatization and morphology (Romance-language inflection) | | | ○ | ● | | | | ○ | | | |
| A8 | Noun chunks and dependency parsing (incl. `Matcher` fallbacks, aspect pairs) | | | | ● | | | | | | | ○ |
| A9 | displacy SVG rendering | | | | ● | | | | ○ | | | |
| A10 | Machine translation with MarianMT / OPUS-MT (sentence splitting, placeholder behavior) | | | ○ | ○ | | ● | | | | | ○ |
| A11 | Multilingual awareness of ES/IT/FR (politeness forms, accents, tokenization quirks) | | | ○ | ○ | ○ | ● | | | | ○ | ○ |

### B. Data skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | pandas/pyarrow: Parquet loading, sampling, cleaning (e.g., "No Negative" placeholders) | | | ○ | ○ | ● | | | | | | ○ |
| B2 | Hugging Face Hub downloads at build time (`huggingface_hub`, datasets, model snapshots) | | | | | ● | ● | | | ○ | | |
| B3 | JSON data-contract design and schema validation | ● | | ○ | ○ | ● | ○ | ○ | ○ | | ○ | |
| B4 | Dataset and model licensing, attribution | | | | ○ | ● | ○ | | | | | ● |

### C. Evaluation and research skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | MT evaluation (NLTK `corpus_bleu`, chrF), test-set design | | | ○ | | | ○ | | | | | ● |
| C2 | Classification metrics (accuracy, confusion matrix) for VADER vs. labels | | | ○ | | | | | | | | ● |
| C3 | Ablation design (with vs. without entity masking) | | | | ○ | | ○ | | | | | ● |
| C4 | Academic/technical writing (report, methodology, limitations) | ○ | ○ | ○ | ○ | | | | | | | ● |

### D. Browser runtime skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | Pyodide: `loadPackage("nltk")`, virtual filesystem, Python↔JS conversion | | | ○ | | | | ● | | | | |
| D2 | Web Workers and message-passing APIs | | | | | | ○ | ● | ○ | | | |
| D3 | Transformers.js / ONNX Runtime Web (local models, `allowRemoteModels=false`, WASM/WebGPU backends, quantized models) | | | | | | ● | ○ | ○ | | | |
| D4 | Browser performance: lazy loading, memory, caching, warm-up, progress indicators | | | | | | ○ | ● | ● | ○ | ○ | |
| D5 | (Stretch) Unofficial spaCy-on-Pyodide wheels | | | | ○ | | | ● | | | | |

### E. Frontend skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | Vite + modern JS (or React), ES modules | | | | | | ○ | ○ | ● | ○ | ○ | |
| E2 | UI/UX for a translator (direction picker, analysis panel, entity highlighting) | | | | | | | | ● | | | |
| E3 | Data visualization (charts for insights and evaluation) | | | | | | | | ● | | | ○ |
| E4 | Accessibility and responsive layout | | | | | | | | ● | | ○ | |

### F. Build, deploy and quality skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | Netlify configuration (`netlify.toml`, `PYTHON_VERSION`/`NODE_VERSION`, publish dir, headers) | ○ | | | | | | | | ● | | |
| F2 | Netlify platform limits (build timeout, file size, bandwidth/credits; no Python Functions) | ○ | | | | | ○ | | | ● | | |
| F3 | Python packaging (`requirements.txt`, spaCy model wheels, CPU-only torch) | | | ○ | ○ | ○ | ○ | | | ● | | |
| F4 | Build caching and reproducibility (pinned versions, deterministic sampling seeds) | | | ○ | ○ | ○ | | | | ● | ○ | |
| F5 | Python unit testing (pytest) for build scripts | | | ○ | ○ | ○ | ○ | | | | ● | |
| F6 | End-to-end browser testing (Playwright), network-request auditing | | | | | | | ○ | ○ | | ● | |
| F7 | Git/GitHub workflow (branches, PRs, reviews, merges to `main`) | ● | | ○ | ○ | ○ | ○ | ○ | ○ | ● | ○ | ○ |

### G. Coordination and agent-design skills
| # | Skill | ORC | META | NLTK | SPACY | DATA | MT | PYO | FE | BUILD | QA | EVAL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | Task decomposition, dependency sequencing, milestone planning | ● | ○ | | | | | | | | | |
| G2 | Architecture compliance (enforce doc 07; reject outside-server designs) | ● | ○ | | | | | | | ○ | ● | |
| G3 | Prompt and role engineering for agents (system prompts, context packs, tool scopes) | ○ | ● | | | | | | | | | |
| G4 | Agent output auditing and feedback loops (rubrics, retros, roster changes) | ○ | ● | | | | | | | | ○ | |
| G5 | Handoff and interface documentation (who produces/consumes which file) | ● | ● | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ○ |

---

## 3. Shared skills at a glance (where collaboration happens)

| Shared skill | Agents | Why they overlap |
|---|---|---|
| Tokenization and normalization (A1, A2) | NLTK ●, DATA, MT, PYO, SPACY | Sentence splits feed MT; cleaned text feeds both libraries; the worker runs the same tokenizer at runtime |
| Entity handling (A6) | SPACY ●, MT, DATA, EVAL | spaCy builds the gazetteer, MT masks/unmasks, DATA curates landmarks, EVAL measures the ablation |
| VADER (A3) | NLTK ●, PYO, EVAL | Same analyzer at build time and in Pyodide; EVAL scores it |
| Lemmas (A7) | SPACY ●, NLTK, FE | spaCy exports the lemma lexicons, FE renders the word breakdown |
| JSON data contracts (B3) | ORC ●, DATA ●, NLTK, SPACY, MT, PYO, FE, QA | Every build output is consumed by the frontend; QA validates the schemas |
| Hub downloads at build time (B2) | DATA ●, MT ●, BUILD | Dataset and ONNX/MarianMT models arrive during the build only |
| Transformers.js / browser performance (D3, D4) | MT ●, PYO ●, FE ●, BUILD, QA | Model loading, worker loading and UI loading states must line up |
| Python packaging and reproducibility (F3, F4) | BUILD ●, NLTK, SPACY, DATA, MT, QA | Every Python agent adds dependencies; BUILD pins them and keeps the build within the timeout |
| Architecture compliance (G2) | ORC ●, QA ●, META, BUILD | ORC enforces it in planning; QA verifies it (no non-Netlify requests); BUILD keeps runtime static |
| Handoff documentation (G5) | ORC ●, META ●, all | Every agent documents what it produces and consumes |

## 4. Working agreements for all agents
1. **No outside servers at runtime.** Outside downloads happen only in the Netlify build. QA fails any build where the live site requests a non-Netlify host.
2. **No Python in Netlify Functions.** Python runs only in the build step or in Pyodide.
3. **Contracts first.** DATA and ORC publish the JSON schemas (doc 07, "Build-time outputs") before producers or consumers write code.
4. **Small PRs per agent**, reviewed by at least one agent that shares the skill (see the matrices), merged to `main` by ORC.
5. **META reviews the roster at each milestone** and may split, merge or re-scope roles. Any change is recorded in this file.
