---
name: json-data-contracts
description: "The build-output JSON contracts from doc 07 (gazetteer, lemmas, phrasebook, insights, eval) and how to change them safely. Use before producing or consuming any file under web/public/data/."
metadata:
  roster-code: B3
  owners: [orchestrator, data-engineer]
  shared-with: [nltk-expert, spacy-expert, mt-engineer, pyodide-engineer, frontend-engineer, qa-engineer]
---

# JSON data contracts (B3)

**Owner (accountable):** `orchestrator`, `data-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `mt-engineer`, `pyodide-engineer`, `frontend-engineer`, `qa-engineer`

- Contracts (doc 07, 'Build-time outputs'): `gazetteer.json`, `lemmas_{lang}.json`, `phrasebook.json`, `insights.json`, `eval.json`, `svg/*.svg`.
- Contracts come first: DATA + ORC publish/approve a JSON Schema in `schemas/` before producers or consumers write code.
- Every file carries `"version"` and `"generated_at"`; breaking changes bump the version and need ORC approval.
- QA validates every build output against its schema (pytest).
- Keep files small: aggregates only; round floats; no raw review text.
- Reference: `docs/07-all-netlify-exam-architecture.md` (Build-time outputs)
