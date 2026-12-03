---
name: spacy-pipelines
description: "spaCy pipelines for en_core_web_sm, es_core_news_sm, it_core_news_sm, fr_core_news_sm; nlp.pipe batching, disabling components, model install at build time. Use when loading or running spaCy over the corpus."
metadata:
  roster-code: A5
  owners: [spacy-expert]
  shared-with: [data-engineer, netlify-build-engineer]
---

# spaCy pipelines and batching (A5)

**Owner (accountable):** `spacy-expert`
**Shared with (working competence):** `data-engineer`, `netlify-build-engineer`

- Models (v3.8): `en_core_web_sm` (12 MB, MIT, components tok2vec/tagger/parser/senter/attribute_ruler/lemmatizer/ner), `es_core_news_sm`, `it_core_news_sm` (CC BY-NC-SA 3.0), `fr_core_news_sm` (LGPL-LR).
- Install in the Netlify build via pip wheel URLs in `requirements.txt` (github.com/explosion/spacy-models/releases).
- Use `nlp.pipe(texts, batch_size=..., disable=[...])` for the corpus; disable components you do not need (e.g. only NER → disable tagger/parser/lemmatizer).
- `n_process` adds overhead; prefer one process with a larger batch on the Netlify build box.
- spaCy never runs at runtime in this project (only build time; optional Pyodide stretch).
- Reference: `knowledge/spacy-expert/01-pipelines-and-models.md`, `07-nlp-pipe-batching.md` · https://spacy.io/usage/processing-pipelines
