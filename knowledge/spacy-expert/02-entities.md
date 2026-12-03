# Named entities (doc.ents)

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/linguistic-features#named-entities
- https://spacy.io/api/span
- https://spacy.io/api/entityrecognizer

```python
doc = nlp("We stayed near La Rambla in Barcelona with Hotel Arts staff.")
for ent in doc.ents:
    print(ent.text, ent.start_char, ent.end_char, ent.label_)
spacy.explain("GPE")   # 'Countries, cities, states'
```
- Token-level IOB: `token.ent_iob_` (B/I/O) and `token.ent_type_`.
- Set entities manually: `doc.ents = [Span(doc, start, end, label="FAC")]` or `doc.set_ents(...)`.
- `sm` models are fast but miss many names, especially lowercase or rare ones. Report coverage.

## Gazetteer build (project)
1. Run NER over the sampled reviews with `nlp.pipe` (only `ner` + its dependencies enabled).
2. Keep EN labels `GPE, LOC, FAC, ORG, PERSON`; ES/IT/FR labels `LOC, ORG, PER` (MISC is noisy).
3. Normalize whitespace, strip leading articles ("the"), count per city, keep `count >= 3`.
4. Merge the hand-made landmark list (`data/landmarks.csv`) with `source: "manual"`.
5. Emit `gazetteer.json`: `{"version":1,"entries":[{"text","label","city","count"}]}`, sorted by length desc for longest-match masking.
