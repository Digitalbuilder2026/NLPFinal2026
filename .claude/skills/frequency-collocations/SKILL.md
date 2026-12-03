---
name: frequency-collocations
description: "NLTK FreqDist, n-grams and collocation finders with association measures (PMI, likelihood ratio, chi-square, Student's t). Use to mine phrasebook candidates and per-city insights from reviews."
metadata:
  roster-code: A4
  owners: [nltk-expert]
  shared-with: [data-engineer, evaluation-analyst]
---

# Frequency distributions and collocations (A4)

**Owner (accountable):** `nltk-expert`
**Shared with (working competence):** `data-engineer`, `evaluation-analyst`

- `FreqDist(tokens).most_common(n)`; `ConditionalFreqDist` for per-city counts.
- `BigramCollocationFinder.from_words(tokens)` / `TrigramCollocationFinder`; filters: `apply_freq_filter(n)`, `apply_word_filter(fn)`, `apply_ngram_filter(fn)`.
- Rank with `finder.nbest(BigramAssocMeasures.likelihood_ratio, k)`. PMI over-rewards rare pairs: always apply a frequency filter first.
- Project recipe: tokens → lowercase, isalpha, stopword-filtered words → bigrams/trigrams with freq ≥ 20 → top 50 per city and per sentiment class → candidates for `phrasebook.json` and `insights.json`.
- Reference: `knowledge/nltk-expert/05-collocations.md` · https://www.nltk.org/howto/collocations.html
