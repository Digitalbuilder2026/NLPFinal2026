# Collocations and n-gram association measures

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/howto/collocations.html
- https://www.nltk.org/api/nltk.collocations.html
- https://www.nltk.org/api/nltk.metrics.association.html

## API (from the NLTK collocations howto)
```python
import nltk
from nltk.collocations import BigramCollocationFinder, TrigramCollocationFinder
bigram_measures = nltk.collocations.BigramAssocMeasures()
trigram_measures = nltk.collocations.TrigramAssocMeasures()
finder = BigramCollocationFinder.from_words(words)            # optional window_size=N
finder.apply_freq_filter(3)                                    # drop n-grams seen < 3 times
finder.apply_word_filter(lambda w: len(w) < 3 or w.lower() in ignored_words)
finder.apply_ngram_filter(lambda w1, w2: ...)                  # custom n-gram filter
finder.nbest(bigram_measures.pmi, 10)                          # top 10 by PMI
finder.score_ngrams(bigram_measures.likelihood_ratio)          # [(ngram, score), ...]
```
- Measures: `raw_freq`, `pmi`, `likelihood_ratio`, `chi_sq`, `student_t`, `poisson_stirling`, `jaccard`, `dice`, `mi_like`, `phi_sq`, `fisher`.
- `from_documents(list_of_token_lists)` avoids n-grams across document boundaries (use it per review).
- PMI strongly favors rare pairs. Always use a frequency filter first. Likelihood ratio is more robust for small counts.

## Project recipe (phrasebook + insights)
1. Per review: `word_tokenize` → lowercase → `isalpha()` → keep stopwords for trigrams like "close to the" only if useful; usually drop.
2. `BigramCollocationFinder.from_documents(reviews)`; `apply_freq_filter(20)`.
3. Rank by `likelihood_ratio`; take the top 50 per city and per sentiment class (from VADER).
4. Hand-curate into phrasebook categories (hotel, food, transport, problems); record `source: "collocation:<bigram>"`.
