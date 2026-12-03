---
name: nltk-stopwords-normalization
description: "NLTK stopword lists (english/spanish/italian/french) and text normalization (lowercasing, isalpha filtering). Use when cleaning corpus text for frequency or collocation analysis."
metadata:
  roster-code: A2
  owners: [nltk-expert]
  shared-with: [spacy-expert, data-engineer]
---

# NLTK stopwords and normalization (A2)

**Owner (accountable):** `nltk-expert`
**Shared with (working competence):** `spacy-expert`, `data-engineer`

- `from nltk.corpus import stopwords; stopwords.words("english")` (also "spanish", "italian", "french"); needs the `stopwords` data package.
- Normalize for counting: lowercase, keep `t.isalpha()`, drop stopwords. Keep original text for display.
- Use stopword removal ONLY for statistics (FreqDist, collocations, phrasebook search). Never before translation or spaCy parsing.
- Pair with spaCy lemmas when counting inflected ES/IT/FR words.
- Reference: `knowledge/nltk-expert/03-stopwords-freqdist.md` · https://www.nltk.org/book/ch02.html
