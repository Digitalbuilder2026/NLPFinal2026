---
name: vader-sentiment
description: "NLTK VADER sentiment (SentimentIntensityAnalyzer, compound thresholds, English-only pivot). Use for the tone warning, corpus sentiment labels, or VADER evaluation."
metadata:
  roster-code: A3
  owners: [nltk-expert]
  shared-with: [pyodide-engineer, evaluation-analyst]
---

# VADER sentiment (A3)

**Owner (accountable):** `nltk-expert`
**Shared with (working competence):** `pyodide-engineer`, `evaluation-analyst`

- `from nltk.sentiment.vader import SentimentIntensityAnalyzer` → `polarity_scores(text)` returns `neg, neu, pos, compound` (compound in [-1, 1]). Needs `vader_lexicon`.
- Handles punctuation emphasis (!!!), ALL CAPS, boosters (very), negation, contrastive "but", emoticons and slang.
- Thresholds: compound ≥ 0.05 positive, ≤ -0.05 negative, else neutral. App tone warning: compound ≤ -0.5.
- VADER is English-only: for ES/IT/FR input, score the English translation (pivot) and say so in the UI.
- Same analyzer must run at build time (Python) and in Pyodide; keep the lexicon version identical.
- Reference: `knowledge/nltk-expert/04-vader.md` · https://www.nltk.org/howto/sentiment.html
