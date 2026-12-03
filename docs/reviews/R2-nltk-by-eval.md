# R2 — evaluation-analyst reviews nltk-expert W1
Verdict: **approve with fixes**. 7 tests pass; Barcelona block 2.5 s, schema OK.

| # | sev | file | finding | fix |
|---|---|---|---|---|
| 1 | major | nltk_part.py:132-140, 232-257 | complaint phrases lose negation (stopwords remove no/not/didn…) | negation-keeping normalize variant for praise/complaint mining only; test "no kettle" |
| 2 | major | nltk_part.py:154-181 | VADER sees split contractions ("didn t work well" → positive) | restore contractions in data cleaning (data-engineer); guard in _field_sentences; test |
| 3 | minor | nltk_part.py:262 | "sentence-level" is field-level on this corpus | docstring note |
| 4 | minor | nltk_part.py:332 | BLEU tokens not NFC; ¿/¡ attached | NFC + split leading ¿/¡ |
| 5 | minor | nltk_part.py:357 | chrF case-sensitive, NLTK β=3 sentence-averaged | lowercase+NFC or document |
| 6 | minor | nltk_part.py:226 | PMI trigrams freq≥3 surface one-offs | min freq 5 or LR ranking |
| 7 | minor | tests/test_nltk_part.py | missing tests: boundaries, phrase content, null correlation, negation | add 4 tests |
| 8 | minor | nltk_part.py:53 | duplicate "us"; post-stopword counting undocumented | dedupe; docstring |
