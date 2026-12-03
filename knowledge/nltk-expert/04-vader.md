# VADER sentiment in NLTK

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/howto/sentiment.html
- https://www.nltk.org/api/nltk.sentiment.vader.html
- https://github.com/cjhutto/vaderSentiment (README: scoring thresholds)
- Hutto, C.J. & Gilbert, E.E. (2014). VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text. ICWSM-14.

## API
```python
from nltk.sentiment.vader import SentimentIntensityAnalyzer   # needs vader_lexicon
sia = SentimentIntensityAnalyzer()
sia.polarity_scores("The room was dirty and the staff was rude!")
# -> {'neg': ..., 'neu': ..., 'pos': ..., 'compound': ...}
```
- `compound` is the normalized sum of lexicon valences, in [-1, 1]. `neg/neu/pos` are proportions that sum to ~1.
- Rules (NLTK howto examples): punctuation emphasis (`"VADER is very smart, handsome, and funny!!!"` scores higher), ALL-CAPS emphasis, degree modifiers (`very`, `kind of`), contrastive `but`, negation (`not good`), emoticons, slang (`sux`), and emoji descriptions.
- Standard thresholds (VADER README): positive `compound >= 0.05`, negative `compound <= -0.05`, neutral otherwise.

## Project usage
- Tone warning in the UI: `compound <= -0.5` on English text.
- VADER is **English-only**. For ES/IT/FR → EN, score the English output (pivot). For EN → X, score the input. Label the score "English side".
- Build-time: label review texts; evaluation compares predictions to the 515K dataset fields (`Positive_Review` vs `Negative_Review`). See `evaluation-analyst` notes.
- The same `vader_lexicon` package must ship to Pyodide so browser scores match build scores.
