# Page specs (from doc 07)

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md (Pages, Runtime request flow)

| Page | Must show | Data |
|---|---|---|
| Translate | 6-direction picker + swap, input (≤500 chars) with counter, translation by sentence, highlighted protected entities, analysis panel (sentences, tokens, VADER, word breakdown), tone warning (compound ≤ -0.5), phrasebook match + parse SVG | NLTK worker, `translator.js`, `gazetteer.json`, `lemmas_*.json`, `phrasebook.json` |
| Phrasebook | Search by word or lemma, category filters (hotel, food, transport, problems), ES/IT/FR translations, parse SVG, source collocation | `phrasebook.json`, `svg/*.svg` |
| Insights | City selector (Barcelona/Milan/Paris), top bigrams, praise vs. complaint phrases, top landmarks, aspect pairs | `insights.json` |
| Evaluation & How it works | BLEU per direction, VADER confusion matrix + accuracy, masking ablation, architecture diagram, credits/licenses | `eval.json` |
- Label clearly which parts are NLTK (live) and which are spaCy (build-time). Graders need to see both libraries.
