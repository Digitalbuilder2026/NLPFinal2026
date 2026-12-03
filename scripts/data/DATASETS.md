# Dataset card (build inputs)

Owner: data-engineer. Keep in sync with `knowledge/data-engineer/06-licenses.md`, `CREDITS.md` and the Evaluation page credits.
Principle: raw review text exists only in `build/sample.json` (git-ignored). The site receives aggregates only.

## 1. 515K Hotel Reviews Data in Europe (corpus for NLTK/spaCy/insights)

| Item | Value |
|---|---|
| Hugging Face mirror | https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe (card tag: `apache-2.0`) |
| Kaggle original | https://www.kaggle.com/datasets/jiashenliu/515k-hotel-reviews-data-in-europe (Kaggle page lists CC0; could not be re-fetched from the build container, verify before the final report) |
| Origin | Booking.com reviews of ~1,490 luxury hotels in Amsterdam, Barcelona, London, Milan, Paris, Vienna (collected 2015-2017) |
| Revision used | `refs/convert/parquet` resolved to `8c0e34020a146fcf5caec2d5798a350f41003086`, file `default/train/0000.parquet` (resolved 2026-12-03) |
| Fallback | `Hotel_Reviews.csv` at main commit `cdaea79962c5d667dd5177956ef0353001f6ade3` (238 MB) |
| Rows | 515,738 total; Barcelona 60,149, Milan 37,207, Paris 59,928 |
| Columns read | `Hotel_Address`, `Hotel_Name`, `Review_Date`, `Positive_Review`, `Negative_Review`, `Reviewer_Score` |

Cleaning (`scripts/data/sample_reviews.py`):
1. City = token before the country at the end of `Hotel_Address` ("United Kingdom" handled); keep Barcelona, Milan, Paris.
2. Strip, NFC-normalize, collapse whitespace. Whole-field placeholders (`No Negative`, `No Positive`, `Nothing`, `N A`, `NA`, `None`, case-insensitive) become `""`.
3. Date `M/D/YYYY` to `YYYY-MM-DD`. Drop rows where both texts are empty (155) and exact duplicates (538).
4. Sample 3,000 per city (`SAMPLE_PER_CITY`) with `random_state=SEED` (2026) after a deterministic sort, so the result does not depend on file order. IDs `BCN-00001`, `MIL-00001`, `PAR-00001`.
5. `score_label`: `neg` if `Reviewer_Score` < 6.0, `pos` if >= 8.5, else `neu`.

Share of empty fields in the three cities (before sampling): positive 6.7 %, negative 32.1 %.
Sample label distribution (neg / neu / pos): Barcelona 275 / 876 / 1849, Milan 298 / 1042 / 1660, Paris 290 / 938 / 1772.
Known bias: scores skew positive (about 58 % pos), so VADER accuracy must be read per class, not only overall.

Privacy/licensing: reviews are public Booking.com text without reviewer names; only counts, phrases and entity names are shipped.

## 2. Tatoeba (evaluation pairs only)

| Item | Value |
|---|---|
| Source | https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt, sentences from https://tatoeba.org/en/downloads |
| License | CC BY 2.0 FR (attribute Tatoeba contributors) |
| Access | Gated ("auto"): accept terms once on the Hub; the build needs `HF_TOKEN` (Netlify build env var only) |
| Files | `data/test/tatoeba-test.eng-spa.tsv`, `eng-ita`, `eng-fra` |
| Selection | 3-25 words on both sides, dedupe on English, `EVAL_MAX_PAIRS` (200) per language, seeded; `build/tatoeba_pairs.json` |
| Without token | file contains `"skipped": true`; evaluation falls back to our own pairs |

Caveat (contamination): OPUS-MT was trained on OPUS data that can include Tatoeba, so BLEU on Tatoeba may be optimistic. Report it next to the traveler-phrase BLEU. The TSV column layout is parsed defensively and was not verified against a downloaded file in this container (no token).

## 3. Hand-written traveler pairs and phrase seeds

- `scripts/eval/traveler_pairs.json` (evaluation-analyst): our own sentences and references, no third-party license.
- `scripts/data/phrases_seed.json`: 86 English phrases written for this project (basics, hotel, food, transport, directions, problems), keywords checked against corpus bigram counts (all >= 5 occurrences in the sample after stopword removal).

## 4. Other candidates (not used)

- `argilla/tripadvisor-hotel-reviews` (CC BY-NC 4.0): text is lowercased and stopword-stripped, useless for collocations/NER.
- FLORES+ (CC BY-SA 4.0, gated): longer news sentences, not traveler style.
