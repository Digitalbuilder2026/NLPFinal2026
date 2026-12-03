# JSON data contracts (producer view)

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md (Build-time outputs)
- https://json-schema.org/learn/getting-started-step-by-step

| File | Producer | Consumers |
|---|---|---|
| `data/gazetteer.json` | spacy-expert | mt-engineer (`entities.js`), frontend-engineer |
| `data/lemmas_{lang}.json` | spacy-expert | frontend-engineer |
| `data/phrasebook.json` | data-engineer + nltk-expert + spacy-expert + mt-engineer | frontend-engineer |
| `data/insights.json` | data-engineer + nltk-expert + spacy-expert | frontend-engineer |
| `data/eval.json` | evaluation-analyst | frontend-engineer |
- One JSON Schema per file in `schemas/` (draft 2020-12). Every file has `"version"` and `"generated_at"`.
- Validate in pytest with `jsonschema.validate(instance, schema)`.
- Size budget: each data file < 1 MB (gzip makes it smaller still). No raw review text.
