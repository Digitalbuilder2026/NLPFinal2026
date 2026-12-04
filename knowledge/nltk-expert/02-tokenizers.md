# NLTK tokenizers

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/api/nltk.tokenize.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html
- https://www.nltk.org/book/ch03.html
- Update 2026-12-04 (meta-agent W4): www.nltk.org was unreachable from the container, so the "Project findings" section is **verified against installed packages**: NLTK 3.10.4 in the build venv (`requirements.txt`, `.venv/.../nltk/tokenize/punkt.py`) and NLTK 3.9.4 in Pyodide (`web/public/pyodide/nltk-3.9.4-py3-none-any.whl`), via `tests/test_nlp_runtime.py` parity tests.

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
- Translate page: Punkt per language → one MT call per sentence; then `word_tokenize(s, language=..., preserve_line=True)` per sentence (we already split sentences).
- Corpus stats (build): lowercase + `isalpha()` filter after tokenizing.
- Map codes: `{"en":"english","es":"spanish","it":"italian","fr":"french"}`.

## Project findings (W2b, R6; code in `web/src/py/nlp_runtime.py`, kept in sync with `scripts/nlp/nltk_part.py`)
- **Version skew is real.** Pyodide ships NLTK **3.9.4**, the build uses **3.10.4**. 3.9.4 tokenizes Italian `"Dov'è"` / `"dov'e"` as `dov`, `'`, `è`; 3.10.4 keeps `dov'è` whole. We re-join `[prefix, "'", rest]` first, then apply our own elision split, so both versions give identical tokens. Any tokenizer change needs the parity test in `tests/test_nlp_runtime.py`.
- **Elision is split by us, not by Treebank.** Earlier note said French `l'hôtel` "stays one token"; the runtime now splits the elided prefix for fr/it (`l'` + `hôtel`, `dov'` + `è`) using a per-language prefix list, so stopword/lemma lookups see the bare word. Curly apostrophes (U+2019, U+02BC) are mapped to `'` first (with NFC).
- **Spanish `¿`/`¡`** are glued to the next word by Treebank (`¿Dónde`) → non-alpha, misses stopwords/lemmas. Leading runs are split into their own tokens for `es`.
- **Punkt abbreviations are per language and must be added by us.** Stock Punkt splits after `Mme.`, `Sr.`, `Sig.` etc., which cuts names across MT calls. We load `PunktTokenizer(<language>)` and add lowercase, period-less entries to `tok._params.abbrev_types` (en: mr, mrs, dr, prof, p.m …; es: sr, sra, srta, av, avda, ud …; it: sig, sig.ra, dott, avv, p.zza, v.le, c.so …; fr: m, mme, mlle, mm, bd, av …). Deliberately not added: `no`, `st`, `pl` (ambiguous). Caveat: `_params` is a private attribute (present in 3.9.4 and 3.10.4); re-check on any NLTK bump.
- The review corpus is ASCII-folded and punctuation-free with split contractions (`wasn t`); the data layer restores contractions before NLTK sees it (R1 #2, R2 #2). Sentence splitting on corpus text is therefore field-level, not sentence-level.
