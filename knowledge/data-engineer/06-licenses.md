# Licenses and attribution

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe
- https://huggingface.co/Helsinki-NLP/opus-mt-en-es
- https://spacy.io/models
- https://tatoeba.org/en/terms_of_use
- https://github.com/cjhutto/vaderSentiment (MIT)
- Update 2026-12-04 (meta-agent W4), checked live via the Hub API: https://huggingface.co/api/models/Xenova/opus-mt-en-es , https://huggingface.co/api/models/Helsinki-NLP/opus-mt-{en-es,es-en,en-it,it-en,en-fr,fr-en} , https://huggingface.co/api/datasets/Helsinki-NLP/tatoeba_mt , https://huggingface.co/api/datasets/Dricz/515k-Hotel-Reviews-In-Europe . spaCy model licenses verified against the installed packages' `meta.json` (3.8.0), since spacy.io could not be re-checked from the container. Kaggle CC0 is still unverified (kaggle.com unreachable).

| Asset | License | Note |
|---|---|---|
| 515K Hotel Reviews (Kaggle / HF mirror) | HF mirror tagged `license:apache-2.0` (verified 2026-12-04); Kaggle page lists CC0 (unverified from container) | Cite both |
| argilla/tripadvisor-hotel-reviews | CC BY-NC 4.0 | Not used |
| Tatoeba via `Helsinki-NLP/tatoeba_mt` | HF tag `license:cc-by-2.0` (verified 2026-12-04, gated `auto`); Tatoeba's own terms say **CC BY 2.0 FR** | Attribute Tatoeba contributors; we cite CC BY 2.0 FR (the source) and mention the HF tag |
| Helsinki-NLP/opus-mt-{en-es,es-en,en-it,it-en,en-fr,fr-en} | `apache-2.0` on all six cards (verified 2026-12-04) | Cite Tiedemann & Thottingal (2020) |
| Xenova/opus-mt-* ONNX ports | **No license tag** on the card (only `base_model:quantized:Helsinki-NLP/...`, verified 2026-12-04) | State "Apache-2.0, inherited from the Helsinki-NLP base model; the port carries no separate license tag" (as the Evaluation credits do) |
| spaCy library | MIT | |
| en_core_web_sm 3.8.0 | MIT (`meta.json`) | |
| es_core_news_sm 3.8.0 | GNU GPL 3.0 (`meta.json`) | Fine for coursework; list it |
| it_core_news_sm 3.8.0 | CC BY-NC-SA 3.0 (`meta.json`) | Non-commercial |
| fr_core_news_sm 3.8.0 | LGPL-LR (`meta.json`) | |
| NLTK | Apache-2.0 | VADER lexicon MIT |
| Pyodide | MPL-2.0 | Transformers.js Apache-2.0; ONNX Runtime MIT |
- There is no `CREDITS.md`; the single credits list is `web/src/content/evaluation.js` (`credits`, owner evaluation-analyst) plus `scripts/data/DATASETS.md`. Keep this table, DATASETS.md and that list in sync.
