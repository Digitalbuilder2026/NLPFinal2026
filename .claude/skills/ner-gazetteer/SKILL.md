---
name: ner-gazetteer
description: "spaCy NER (doc.ents, labels per language) and building gazetteer.json plus EntityRuler patterns for entity protection during translation. Use for anything about protecting names of places, hotels or landmarks."
metadata:
  roster-code: A6
  owners: [spacy-expert]
  shared-with: [data-engineer, mt-engineer, evaluation-analyst]
---

# Named entities and the gazetteer (A6)

**Owner (accountable):** `spacy-expert`
**Shared with (working competence):** `data-engineer`, `mt-engineer`, `evaluation-analyst`

- `for ent in doc.ents: ent.text, ent.start_char, ent.end_char, ent.label_`.
- EN labels (OntoNotes): GPE, LOC, FAC, ORG, PERSON, DATE, TIME, MONEY, ... ES/IT/FR models: LOC, MISC, ORG, PER only.
- Gazetteer: run NER over the sampled reviews, keep PERSON/ORG/GPE/LOC/FAC (EN) and PER/ORG/LOC (ES/IT/FR), count, filter by min count, add a hand-made landmark list, emit `{"entries":[{"text","label","city","count"}]}`.
- EntityRuler: `nlp.add_pipe("entity_ruler", before="ner")` with patterns from the landmark list improves recall; `overwrite_ents=True` if added after `ner`.
- Runtime masking (JS, owned with mt-engineer): longest-match first, placeholders `XENT0X`, restore after MT.
- Reference: `knowledge/spacy-expert/02-entities.md`, `05-entityruler-matchers.md` · https://spacy.io/usage/linguistic-features#named-entities
