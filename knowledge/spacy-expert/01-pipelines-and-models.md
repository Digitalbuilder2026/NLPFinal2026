# spaCy pipelines and the four *_sm models

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/processing-pipelines
- https://spacy.io/models
- https://spacy.io/models/en#en_core_web_sm
- https://spacy.io/models/es
- https://spacy.io/models/it
- https://spacy.io/models/fr
- https://spacy.io/usage/models#download

## Loading and inspecting
```python
import spacy
nlp = spacy.load("en_core_web_sm")
nlp.pipe_names   # ['tok2vec','tagger','parser','attribute_ruler','lemmatizer','ner']
doc = nlp("Where is the Sagrada Familia?")
```
- `spacy.load` reads the package's `config.cfg`, builds the pipeline and loads weights. `nlp(text)` = tokenizer then each component in order.
- Disable/exclude: `spacy.load(name, exclude=["ner"])` (not loaded), `disable=[...]` (loaded but off), or `with nlp.select_pipes(disable=[...]):`.

## Models used (spaCy v3.8 family)
| Model | Lang | Size | Components | NER labels | License |
|---|---|---|---|---|---|
| `en_core_web_sm` | EN | ~12 MB | tok2vec, tagger, parser, senter, attribute_ruler, lemmatizer, ner | 18 OntoNotes labels (CARDINAL, DATE, EVENT, FAC, GPE, LANGUAGE, LAW, LOC, MONEY, NORP, ORDINAL, ORG, PERCENT, PERSON, PRODUCT, QUANTITY, TIME, WORK_OF_ART) | MIT |
| `es_core_news_sm` | ES | ~12 MB | tok2vec, morphologizer, parser, senter, attribute_ruler, lemmatizer, ner | LOC, MISC, ORG, PER | GNU GPL 3.0 (check card) |
| `it_core_news_sm` | IT | ~13 MB | tok2vec, morphologizer, tagger, parser, lemmatizer, attribute_ruler, ner | LOC, MISC, ORG, PER | CC BY-NC-SA 3.0 |
| `fr_core_news_sm` | FR | ~15 MB | tok2vec, morphologizer, parser, senter, attribute_ruler, lemmatizer, ner | LOC, MISC, ORG, PER | LGPL-LR |
> Re-check sizes, components and licenses on each model card when pinning versions (`spacy.io/models/<lang>`). `senter` is disabled by default; the parser sets sentence boundaries.

## Install in the Netlify build
- `python -m spacy download en_core_web_sm` works, but pinning wheel URLs in `requirements.txt` is reproducible:
  `en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl`
- Model minor version must match the installed spaCy minor version (3.8.x ↔ 3.8.x).
