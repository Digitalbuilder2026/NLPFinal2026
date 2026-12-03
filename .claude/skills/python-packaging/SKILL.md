---
name: python-packaging
description: "requirements.txt for the Netlify build: pinned versions, spaCy model wheels by URL, CPU-only torch, nltk data download step. Use when adding or changing a Python dependency."
metadata:
  roster-code: F3
  owners: [netlify-build-engineer]
  shared-with: [nltk-expert, spacy-expert, data-engineer, mt-engineer]
---

# Python packaging for the build (F3)

**Owner (accountable):** `netlify-build-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `mt-engineer`

- Netlify runs `pip install -r requirements.txt` from the base directory automatically (or do it explicitly in the build command).
- Pin exact versions (`==`). spaCy models by wheel URL, e.g. `en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl`.
- torch CPU-only via `--extra-index-url https://download.pytorch.org/whl/cpu` to keep install fast.
- NLTK data: `python -m nltk.downloader -d web/public/nltk_data punkt_tab stopwords vader_lexicon`.
- Every Python agent proposes deps; BUILD owns the file.
- Reference: `knowledge/netlify-build-engineer/02-manage-dependencies.md`
