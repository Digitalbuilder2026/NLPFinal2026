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
Update 2026-12-04 (meta-agent W4): the original 5-step sketch (`data/landmarks.csv`, `source:"manual"`, `"version":1`, PERSON kept) was superseded by the approved contract (plan D1/D2) and the W2b/W3c fixes. Verified against `schemas/gazetteer.schema.json` and `scripts/nlp/spacy_part.py::build_gazetteer_entries`:
1. Run `en_core_web_sm` + EntityRuler (added **before** `ner`) over the English review sample with `nlp.pipe`. Hand-made patterns live in `scripts/nlp/entity_patterns.json` (labels `BRAND`, `LANDMARK`, `TRANSPORT`; optional `canonical`, `lang`, `mask`).
2. Three sources, dedupe case-insensitive with priority **ruler > dataset > ner**: `ruler` (every pattern, count may be 0), `dataset` (`HOTEL` names from `Hotel_Name`, mojibake-repaired or dropped; `hotel_entry_ok` drops too-short names and makes common-word names or single-token names below `HOTEL_MASK_MIN_COUNT` `mask:false`), `ner` (statistical `GPE/LOC/FAC/ORG` only, `count >= min_ner_count` (3); ORG/FAC need len ≥ 4 and count ≥ 5; `GENERIC_NER` stoplist). PERSON/NORP are not kept.
3. Strip one leading article (`the/il/la/le/l'/el/los/les/un/une…`) and re-aggregate counts, except official names in `KEEP_ARTICLE_NAMES` ("La Rambla"); dataset hotel names strip only English "The".
4. **Mask policy** (R4 #2, R5 #2–#4): `mask:true` only for cross-language-invariant proper names. `mask:false` (highlight only) for all statistical NER entries, GPE/LOC (exonyms: Milan → Milano), descriptive names with translatable nouns (Eiffel Tower, Gothic Quarter), and generic/ambiguous words (Metro, Monumentale, Ibis…). In `find_entities`, `mask:false` spans take part in longest match and block shorter masked spans inside them (W3c).
5. Emit `gazetteer.json` = `{"version":"1.0.0","generated_at","placeholder_format":"XENT{n}X","models","stats":{n_entries,by_label,by_source},"entries":[{"text","label","city","count","source","mask","canonical"?,"lang"?}]}`, sorted longest text first, then count; ≤ 5,000 entries. W3c build: 1,327 entries.
