# Stopwords, FreqDist and ConditionalFreqDist

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/book/ch01.html (§3 Computing with Language: Simple Statistics)
- https://www.nltk.org/book/ch02.html (§2 Conditional Frequency Distributions, §4.1 Wordlist Corpora)
- https://www.nltk.org/api/nltk.probability.html

## Stopwords (NLTK Book ch. 2 §4.1)
```python
from nltk.corpus import stopwords
stopwords.fileids()           # includes 'english', 'spanish', 'italian', 'french', ...
sw = set(stopwords.words("english"))
def content_fraction(text):   # example from the book
    content = [w for w in text if w.lower() not in sw]
    return len(content) / len(text)
```
## FreqDist (ch. 1 §3)
```python
from nltk import FreqDist
fdist = FreqDist(tokens)
fdist.most_common(50); fdist["hotel"]; fdist.N(); fdist.hapaxes(); fdist.freq("hotel")
```
- `FreqDist` is a `collections.Counter` subclass: samples → counts.
## ConditionalFreqDist (ch. 2 §2)
```python
from nltk import ConditionalFreqDist
cfd = ConditionalFreqDist((city, w) for city, toks in data for w in toks)
cfd["Paris"].most_common(20); cfd.conditions(); cfd.tabulate(conditions=[...], samples=[...])
```
## Project usage
- Per-city top words / phrases for `insights.json` (`cfd` keyed by city and by sentiment class).
- Stopword filtering ONLY for statistics, never before MT or spaCy parsing.
- The TripAdvisor (argilla) dataset is already lowercased with stopwords removed. Do not run collocations on it expecting natural phrases.
