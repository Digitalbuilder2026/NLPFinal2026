# Processing large corpora with nlp.pipe

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/processing-pipelines#processing
- https://spacy.io/api/language#pipe

```python
for doc in nlp.pipe(texts, batch_size=256, disable=["parser", "lemmatizer"]):
    ...
for doc, ctx in nlp.pipe(((t, meta) for t, meta in rows), as_tuples=True):
    ctx["city"]
```
- `nlp.pipe` streams Docs and is much faster than calling `nlp()` in a loop.
- `as_tuples=True` carries metadata (city, review id) alongside each text.
- `n_process=2+` uses multiprocessing. It helps only for large jobs and adds memory/start-up cost; measure on the Netlify build box before using it.
- Only enable the components you need (NER needs `tok2vec` + `ner`; lemmas need `tagger`/`morphologizer` + `attribute_ruler` + `lemmatizer`).
- Budget: ~9,000 reviews × short texts with `sm` models should take well under a few minutes on CPU. Time it and report it to `netlify-build-engineer`.
