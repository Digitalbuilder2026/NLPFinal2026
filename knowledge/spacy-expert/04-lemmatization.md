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
`{"version":1,"lang":"it","entries":{"andiamo":{"lemma":"andare","pos":"VERB","morph":"Mood=Ind|Number=Plur|Person=1|Tense=Pres"}}}`
- Vocabulary: all phrasebook words in that language + the top 5,000 corpus words. Key by lowercase surface form; keep the first (most frequent) analysis for ambiguous forms.
- The frontend shows "not in lexicon" for misses; no runtime guessing.
