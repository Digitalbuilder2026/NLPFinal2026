---
name: lemmatization-morphology
description: "spaCy lemmatization (rule-based/lookup) and Token.morph for EN/ES/IT/FR, exported as lemmas_{lang}.json for the word-breakdown panel. Use when normalizing words or showing grammar details."
metadata:
  roster-code: A7
  owners: [spacy-expert]
  shared-with: [nltk-expert, frontend-engineer]
---

# Lemmatization and morphology (A7)

**Owner (accountable):** `spacy-expert`
**Shared with (working competence):** `nltk-expert`, `frontend-engineer`

- `token.lemma_`, `token.pos_`, `token.morph` (e.g. `Case=Nom|Person=2|PronType=Prs`).
- English pipelines use a rule-based lemmatizer (`nlp.get_pipe("lemmatizer").mode == "rule"`); tables come from `spacy-lookups-data` (already bundled in trained pipelines).
- Export: for phrasebook vocabulary + top-N corpus words per language → `{"word": {"lemma","pos","morph"}}`.
- Romance inflection matters: andiamo/vanno → andare, fuimos → ir/ser, allons/vont → aller.
- Frontend shows "not in lexicon" for unknown words; never guess a lemma at runtime.
- Reference: `knowledge/spacy-expert/04-lemmatization.md` · https://spacy.io/usage/linguistic-features#lemmatization
