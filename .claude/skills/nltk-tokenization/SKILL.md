---
name: nltk-tokenization
description: "NLTK sentence and word tokenization (punkt_tab, sent_tokenize, word_tokenize, TweetTokenizer) for EN/ES/IT/FR. Use when splitting user input or corpus text into sentences or tokens."
metadata:
  roster-code: A1
  owners: [nltk-expert]
  shared-with: [data-engineer, mt-engineer, pyodide-engineer]
---

# NLTK tokenization (A1)

**Owner (accountable):** `nltk-expert`
**Shared with (working competence):** `data-engineer`, `mt-engineer`, `pyodide-engineer`

- `sent_tokenize(text, language="english"|"spanish"|"italian"|"french")` uses the Punkt model; `word_tokenize(text, language=..., preserve_line=False)` = improved Treebank tokenizer + Punkt.
- Requires the `punkt_tab` data package (NLTK ≥ 3.8.2), not the old pickled `punkt`.
- `wordpunct_tokenize` is regex-only (no data needed), but splits `3.88` into `3 . 88`.
- Use `TweetTokenizer` for messy phone-typed input (emoji, elongated words).
- Project rules: split input into sentences before MT (one MT call per sentence); never strip stopwords before translation; pass the right `language=` for ES/IT/FR input.
- Known pitfall: Punkt mis-splits some abbreviations (Sr., Mme., S.p.A.); test with traveler phrases.
- Reference: `knowledge/nltk-expert/02-tokenizers.md` · https://www.nltk.org/api/nltk.tokenize.html
