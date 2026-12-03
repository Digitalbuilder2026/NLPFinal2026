# Secondary and evaluation datasets

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/datasets/argilla/tripadvisor-hotel-reviews
- https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt
- https://tatoeba.org/en/downloads
- https://huggingface.co/datasets/openlanguagedata/flores_plus

| Dataset | Use | License / access | Caveat |
|---|---|---|---|
| `argilla/tripadvisor-hotel-reviews` (~20k) | Optional extra sentiment data (1–5 ratings) | CC BY-NC 4.0 | Text is **lowercased with stopwords removed**: useless for collocations or NER |
| `Helsinki-NLP/tatoeba_mt` | BLEU test pairs (eng-spa, eng-ita, eng-fra) | CC BY 2.0 FR; **gated** (accept terms on HF; build needs `HF_TOKEN`) | Evaluation-only. OPUS-MT was trained on OPUS, which may include Tatoeba: scores may be optimistic |
| Tatoeba direct export (tatoeba.org downloads) | Alternative source of pairs | CC BY 2.0 FR | Needs our own pairing and cleaning |
| FLORES+ (`openlanguagedata/flores_plus`) | Cleaner benchmark option | CC BY-SA 4.0; gated | Longer, news-style sentences |
- Plan: ~200 pairs per direction + ~50 hand-written traveler phrases (our own, no license issue). Fixed seed. Store the chosen IDs so the set is reproducible.
