# 04 — Free, Public Review Dataset

We need real traveler-written text to (a) mine phrasebook entries with NLTK collocations, (b) evaluate VADER, and (c) extract places/amenities with spaCy. All candidates below were checked on the Hugging Face Hub (Dec 2026).

## ✅ Recommendation

### Primary: **515K Hotel Reviews Data in Europe**
- **HF mirror:** [`Dricz/515k-Hotel-Reviews-In-Europe`](https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe) (Parquet export ~69 MB, 515,738 rows, HF tag `apache-2.0`)
- **Original source:** Kaggle "515K Hotel Reviews Data in Europe" (Jiashen Liu, scraped from Booking.com). The Kaggle page lists it as public domain (CC0). Cite the Kaggle original in the report.
- **Why it fits our use case:** reviews of ~1,490 hotels in **Barcelona (Spain), Milan (Italy), Paris (France)**, Amsterdam, Vienna and London. Three of the six cities are exactly our target destinations. Reviewers come from many countries, and most write in English.
- **Useful columns:** `Hotel_Name`, `Hotel_Address` (city is the last tokens, e.g. "… Barcelona Spain"), `Reviewer_Nationality`, `Positive_Review`, `Negative_Review`, `Reviewer_Score` (2.5–10), `Tags` (e.g. "Leisure trip", "Couple"), `lat`, `lng`, `Review_Date`.
- **Quirks:**
  - Positive and negative text are **separate fields**. Placeholder strings `"No Negative"` / `"No Positive"` must be filtered out.
  - Text is natural, mixed-case English. This is good for spaCy NER and parsing.
  - It is large. **Sample** (e.g., 3–5k reviews per target city) for the Netlify build so it finishes quickly.
- **Built-in labels for evaluation:** `Positive_Review` vs `Negative_Review` is a free gold label for VADER (expect positive compound on one and negative on the other). `Reviewer_Score` gives a second, graded signal.

```python
import pandas as pd
url = ("https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe/"
       "resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet")
df = pd.read_parquet(url)
df["city"] = df["Hotel_Address"].str.split().str[-2]   # Barcelona / Milan / Paris / ... (UK rows end "London United Kingdom" → handle)
target = df[df["city"].isin(["Barcelona", "Milan", "Paris"])]
```

### Secondary: **TripAdvisor Hotel Reviews (20k)**
- [`argilla/tripadvisor-hotel-reviews`](https://huggingface.co/datasets/argilla/tripadvisor-hotel-reviews): 20.5k rows, ~20 MB, **CC BY-NC 4.0** (non-commercial, attribution). Original: Alam et al. 2016 via Kaggle.
- Has a star rating 1–5 (stored in `prediction[0].label`) and `text`.
- ⚠️ **The text is pre-processed:** lowercased, punctuation partly removed, stopwords largely stripped (e.g., *"beautiful accomodations stayed hotel santa maria novella night wished stayed…"*). This **hurts spaCy NER/parsing and makes NLTK stopword removal meaningless**. Use it only for frequency/keyword work or as a VADER-vs-stars benchmark, and mention the caveat.

### Optional multilingual add-ons (for the reverse direction ES/IT/FR → EN)
| Dataset | Languages | Size | License | Use |
|---|---|---|---|---|
| [`cardiffnlp/tweet_sentiment_multilingual`](https://huggingface.co/datasets/cardiffnlp/tweet_sentiment_multilingual) | en, **es, it, fr**, + 4 more | ~15k | see card (Twitter-derived) | Test the "translate → VADER on English" pivot against gold sentiment labels in ES/IT/FR |
| [`mteb/amazon_reviews_multi`](https://huggingface.co/datasets/mteb/amazon_reviews_multi) | en, **es, fr**, de, ja, zh (**no Italian**) | 200k train per language | Amazon's original terms are restrictive (non-commercial research); Amazon withdrew the official copy | Non-travel product reviews; use only if needed |
| Yelp Review Full, IMDB | en | 650k / 50k | "other" | Generic sentiment benchmarks. Not travel-specific, so lower priority |

### Translation evaluation set (needed for BLEU)
The review datasets are monolingual, so we need a small **parallel** set to score OPUS-MT with NLTK's `corpus_bleu`:
- **Tatoeba** sentence pairs (CC BY 2.0 FR): short everyday sentences in EN–ES/IT/FR, close to traveler phrases. Available via `Helsinki-NLP/tatoeba_mt` on the Hub or tatoeba.org exports.
- Or **FLORES-200** dev/devtest (`openlanguagedata/flores_plus`; gated, CC BY-SA 4.0): 1,000+ professional-quality sentences for every pair.
- Plus a hand-written set of ~50 traveler phrases with team-written references.

## Licensing summary for the report
| Dataset | License | OK for class project? | OK for a future commercial Android app? |
|---|---|---|---|
| 515K Hotel Reviews Europe | CC0 (Kaggle) / apache-2.0 (HF tag) | ✅ | ✅ (verify source terms) |
| TripAdvisor 20k (argilla) | CC BY-NC 4.0 | ✅ | ❌ |
| Tatoeba | CC BY 2.0 FR | ✅ | ✅ with attribution |
| amazon_reviews_multi | Amazon terms | ✅ research | ❌ |

> Ship only **derived aggregates** (top collocations, counts, entity lists) in the deployed app, not raw review text. This keeps the deploy small and avoids redistributing review text.
