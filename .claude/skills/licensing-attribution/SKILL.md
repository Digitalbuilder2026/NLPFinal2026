---
name: licensing-attribution
description: "Licenses and attribution for every dataset and model used (515K reviews, TripAdvisor CC BY-NC, Tatoeba CC BY 2.0, OPUS-MT Apache-2.0, spaCy model licenses). Use when adding any asset or writing the credits section."
metadata:
  roster-code: B4
  owners: [data-engineer, evaluation-analyst]
  shared-with: [spacy-expert, mt-engineer]
---

# Dataset and model licensing (B4)

**Owner (accountable):** `data-engineer`, `evaluation-analyst`
**Shared with (working competence):** `spacy-expert`, `mt-engineer`

- 515K Hotel Reviews: Kaggle original (verify CC0) / HF mirror tagged apache-2.0.
- TripAdvisor 20k (argilla): CC BY-NC 4.0. Tatoeba (`Helsinki-NLP/tatoeba_mt`): CC BY 2.0, gated, evaluation-only.
- OPUS-MT models: Apache-2.0. spaCy: en MIT; it CC BY-NC-SA 3.0; fr LGPL-LR; es see model card.
- Keep a `CREDITS.md` and the Evaluation page credits in sync; every new asset needs a row before merge.
- Reference: `docs/04-dataset.md`, `knowledge/data-engineer/06-licenses.md`
