# EntityRuler, Matcher and PhraseMatcher

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/rule-based-matching#entityruler
- https://spacy.io/api/entityruler
- https://spacy.io/usage/rule-based-matching#phrasematcher
- https://spacy.io/api/matcher

## EntityRuler
```python
ruler = nlp.add_pipe("entity_ruler", before="ner")       # patterns win; ner fills the rest
ruler.add_patterns([
  {"label": "FAC", "pattern": "Sagrada Familia"},
  {"label": "GPE", "pattern": [{"LOWER": "san"}, {"LOWER": "sebastián"}]},
])
# after ner instead: nlp.add_pipe("entity_ruler", after="ner", config={"overwrite_ents": True})
```
- Phrase patterns (strings) or token patterns (lists of dicts). `phrase_matcher_attr: "LOWER"` makes phrase patterns case-insensitive.
- Added **before** `ner`: the model respects existing entities. Added **after** `ner`: by default it only adds non-overlapping spans unless `overwrite_ents=True`.
- Save/load with the pipeline (`nlp.to_disk`) or `ruler.to_disk("patterns.jsonl")`.

## Matcher / PhraseMatcher
```python
from spacy.matcher import Matcher, PhraseMatcher
m = Matcher(nlp.vocab); m.add("NP", [[{"POS":"ADJ","OP":"*"},{"POS":"NOUN","OP":"+"}]])
pm = PhraseMatcher(nlp.vocab, attr="LOWER"); pm.add("LANDMARK", [nlp.make_doc(t) for t in names])
for match_id, start, end in m(doc): span = doc[start:end]
```
- Operators: `?`, `*`, `+`, `!`, `{n}`, `{n,m}`. Attributes: `ORTH, LOWER, LEMMA, POS, TAG, DEP, ENT_TYPE, IS_ALPHA, LIKE_NUM, ...`.
- Use `spacy.util.filter_spans` to drop overlapping matches (longest wins).

## Project use
- Landmark list → EntityRuler before `ner` to raise gazetteer recall; report recall with vs. without the ruler.
