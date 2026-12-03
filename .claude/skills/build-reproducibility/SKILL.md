---
name: build-reproducibility
description: "Deterministic, fast builds: pinned versions and model revisions, fixed sampling seeds, cached downloads between builds, build-time budget. Use when the build is slow or outputs change unexpectedly."
metadata:
  roster-code: F4
  owners: [netlify-build-engineer]
  shared-with: [nltk-expert, spacy-expert, data-engineer, qa-engineer]
---

# Build caching and reproducibility (F4)

**Owner (accountable):** `netlify-build-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `qa-engineer`

- Pin: Python packages, spaCy model versions, HF `revision` hashes, Transformers.js and Pyodide versions.
- Seeds: one `SEED` constant shared by sampling and evaluation scripts.
- Cache heavy downloads between builds (Netlify dependency cache / cache plugin); skip work when outputs are up to date.
- Time each build stage and print a summary; budget < 10 minutes total.
- Last resort: commit pre-generated JSON produced by our own scripts (document it).
- Reference: `knowledge/netlify-build-engineer/05-build-time-and-caching.md`
