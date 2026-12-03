# NLTK tokenizers

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/api/nltk.tokenize.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html
- https://www.nltk.org/book/ch03.html

## API
```python
from nltk.tokenize import sent_tokenize, word_tokenize, wordpunct_tokenize, TweetTokenizer
sent_tokenize(text, language="english")            # Punkt sentence splitter (punkt_tab)
word_tokenize(text, language="english", preserve_line=False)
wordpunct_tokenize(text)                            # regex \w+|[^\w\s]+  (no data needed)
TweetTokenizer(preserve_case=True, reduce_len=False, strip_handles=False).tokenize(text)
```
- `word_tokenize` = Punkt sentence split (unless `preserve_line=True`) + improved **Treebank** word tokenizer. It splits contractions: `"Can't"` → `["Ca", "n't"]`.
- Punkt is unsupervised and has per-language parameters. Languages we need are included: `english`, `spanish`, `italian`, `french`.
- Example from the docs: `word_tokenize("Good muffins cost $3.88\nin New York.")` → `['Good', 'muffins', 'cost', '$', '3.88', 'in', 'New', 'York', '.']`; `wordpunct_tokenize` splits `3.88` into `3 . 88`.
- `TweetTokenizer` keeps emoticons/hashtags and `reduce_len=True` shortens "sooooo" → "sooo": good for phone-typed input.

## Project usage
- Translate page: `sent_tokenize(text, language=SRC_LANG_NAME)` → one MT call per sentence.
- Analysis panel: `word_tokenize` per sentence.
- Corpus stats (build): lowercase + `isalpha()` filter after tokenizing.
- Map codes: `{"en":"english","es":"spanish","it":"italian","fr":"french"}`.
- Pitfalls: abbreviations (`Sr.`, `Mme.`, `p.m.`) may split sentences; French elision (`l'hôtel`) stays as one token in Treebank-style output. Test with real traveler phrases.
