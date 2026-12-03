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
2. Strip, NFC-normalize, collapse whitespace. Whole-field placeholders become `""` (case-insensitive, surrounding punctuation ignored): `No Negative`, `No Positive`, `Nothing`, `N A`, `NA`, `None`, `Nil`, `Nope`, `No complaints`, `No comment(s)`, `Nothing really`, `Nothing at all`, `Absolutely nothing`, `Nothing to dislike`, `Nothing to complain about`, `Nothing in particular`, `Not applicable`.
   **Contraction restoration (`CLEANING_VERSION = 2`):** the corpus contains **no punctuation and no apostrophes** (the original data replaced them with a space), so contractions arrive split (`wasn t`, `it s`, `i m`). `restore_contractions` rewrites whitelisted stems: `do/does/did/is/are/was/were/has/have/had/could/would/should/ca/wo/ai/need/must/might/sha` + `n t` (`didn t` to `didn't`), `can t`, `i/you/we/they` + `re/ve/ll/d`, `i m`, `he/she/it/that/there/who/what/here/where/how/let` + `s/ll/d`, `would/could/should/might/must ve`. Other `x s` pairs (`hotel s`, `p m`) are left untouched. This lets VADER see negation and NLTK tokenize `n't`. Sentence boundaries do not exist in the text, so downstream "sentences" are really whole review fields.
3. Date `M/D/YYYY` to `YYYY-MM-DD`. Drop rows where both texts are empty (166 after the extended placeholders) and exact duplicates (538).
4. Sample 3,000 per city (`SAMPLE_PER_CITY`) with `random_state=SEED` (2026) after a deterministic sort, so the result does not depend on file order. IDs `BCN-00001`, `MIL-00001`, `PAR-00001`.
5. `build/sample_stats.json` records `cleaning_version`; `is_current` re-runs the sampler when it differs (the sample schema forbids extra keys in `params`/`source`).
6. `score_label`: `neg` if `Reviewer_Score` < 6.0, `pos` if >= 8.5, else `neu`.

Share of empty fields in the three cities (before sampling): positive 6.8 %, negative 32.8 %.
Sample label distribution (neg / neu / pos): Barcelona 272 / 919 / 1809, Milan 321 / 979 / 1700, Paris 290 / 938 / 1772.
Known bias: scores skew positive (about 58 % pos), so VADER accuracy must be read per class, not only overall.

Known upstream defect (R4 #3): non-ASCII letters in `Hotel_Name` were replaced by a space **in the source Parquet/CSV itself** (checked on the raw `default/train/0000.parquet`, not introduced by our cleaning): `H tel` (Hôtel), `Op ra` (Opéra), `Elys es` (Élysées), `Calder n`, `Th r se`, `Kl ber`. About 150 of the 804 sampled hotel names are affected (nearly all in Paris). The original characters cannot be recovered reliably (one space can stand for different letters, and some names lose a leading capital such as `lys es`), so names are **not repaired** and `CLEANING_VERSION` is unchanged. Consumers (gazetteer HOTEL entries) should filter or tolerate names containing a lone single-letter-gap fragment; spacy-expert has a stopgap filter. Review text has no accented letters either (the corpus is ASCII-folded and punctuation-free).

Privacy/licensing: reviews are public Booking.com text without reviewer names; only counts, phrases and entity names are shipped.

## 2. Tatoeba (evaluation pairs only)

| Item | Value |
|---|---|
| Source | https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt, sentences from https://tatoeba.org/en/downloads |
| License | CC BY 2.0 FR (attribute Tatoeba contributors) |
| Access | Gated ("auto"): accept terms once on the Hub; the build needs `HF_TOKEN` (Netlify build env var only) |
| Revision | pinned to dataset commit `f337793bd1dbb50077995b8df53e16bc58451f33` |
| Files | `data/test/tatoeba-test.eng-spa.tsv`, `eng-ita`, `eng-fra` (layout verified: 4 tab-separated columns `src_lang, tgt_lang, src, tgt`) |
| Selection | 3-25 words on both sides, dedupe on English **and** target side; fewer than 20 usable pairs for a language marks the file `skipped`, `EVAL_MAX_PAIRS` (200) per language, seeded; `build/tatoeba_pairs.json` |
| Without token | file contains `"skipped": true`; evaluation falls back to our own pairs |

Caveat (contamination): OPUS-MT was trained on OPUS data that can include Tatoeba, so BLEU on Tatoeba may be optimistic. Report it next to the traveler-phrase BLEU. Rows are split on `\n` only (not `splitlines()`, which also breaks on U+2028).

## 3. Hand-written traveler pairs and phrase seeds

- `scripts/eval/traveler_pairs.json` (evaluation-analyst): our own sentences and references, no third-party license.
- `scripts/data/phrases_seed.json`: 86 English phrases written for this project (basics, hotel, food, transport, directions, problems), `keywords` are 0-3 **stopword-filtered bigrams** (e.g. "thank you very much" becomes `thank much`, "check in" becomes `early check`) because the NLTK miner removes stopwords before building bigrams. A keyword must name the phrase's own topic; phrases with no topical collocation have `keywords: []` and are emitted as `source: "curated"` by the composer (40 of 86). Wi-Fi spellings are covered (`free wifi`, `free wi`, `wi fi`). Keywords were checked against mined bigram counts; a few topical but rarer ones (3-4 occurrences) stay and simply fall back to `curated`.

## 4. Other candidates (not used)

- `argilla/tripadvisor-hotel-reviews` (CC BY-NC 4.0): text is lowercased and stopword-stripped, useless for collocations/NER.
- FLORES+ (CC BY-SA 4.0, gated): longer news sentences, not traveler style.
