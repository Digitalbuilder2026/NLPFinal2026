# Lemmatization and morphology

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/linguistic-features#lemmatization
- https://spacy.io/api/lemmatizer
- https://spacy.io/usage/linguistic-features#morphology
- https://spacy.io/api/morphology

```python
lemmatizer = nlp.get_pipe("lemmatizer")
lemmatizer.mode          # 'rule' for en_core_web_sm
[t.lemma_ for t in nlp("I was reading the paper.")]   # ['I','be','read','the','paper','.']
t.morph                   # e.g. Mood=Ind|Number=Plur|Person=1|Tense=Pres|VerbForm=Fin
t.morph.get("Tense")      # ['Pres']
```
- Lemmatizer modes: `lookup` (table only) or `rule` (needs POS from tagger/morphologizer + `attribute_ruler`). Tables come from `spacy-lookups-data`. Trained pipelines already include what they need.
- ES/IT/FR pipelines use a `morphologizer` that predicts `pos_` + `morph` together.

## Export contract (`lemmas_{lang}.json`)
Update 2026-12-04 (meta-agent W4): the old sketch (`"version":1`, top 5,000 corpus words) did not match the approved contract or the code. Verified against `schemas/lemmas.schema.json` and `scripts/build_lemmas.py`:
```json
{"version":"1.0.0","generated_at":"2026-12-04T00:00:00Z","lang":"it","model":"it_core_news_sm-3.8.0",
 "stats":{"n_entries":1234,"sources":{"phrasebook":410,"eval_pairs":220}},
 "entries":{"andiamo":{"lemma":"andare","pos":"VERB","morph":"Mood=Ind|Number=Plur|Person=1|Tense=Pres"}}}
```
- Vocabulary, in priority order (first source wins, so `stats.sources` sums to `n_entries`): phrasebook text in that language (`en` or `translations[lang]`) → `scripts/eval/traveler_pairs.json` strings for that language → Tatoeba targets (only when `build/tatoeba_pairs.json` is not skipped) → **EN only:** the **3,000** most frequent surface forms (`TOP_VOCAB`) from a seeded 3,000-review subset of `build/sample.json`. ES/IT/FR get no corpus vocabulary because the review corpus is English.
- Key by lowercase surface form; for ambiguous forms the **most frequent** (lemma, pos, morph) analysis wins (`spacy_part.best_analysis`). `pos` is UPOS (`X` fallback); max 20,000 entries (schema).
- ES/IT/FR edit-tree lemmatizers mis-lemmatize capitalized sentence-initial words: lowercase them before `nlp.pipe` (`decapitalize_sentence_starts`).
- Idempotent: content-hash stamp per language in `build/.lemmas_{lang}.stamp` (W3c).
- The frontend shows "not in lexicon" for misses; no runtime guessing. FE lookup also tries the NLTK elision split (`l'` + word).
