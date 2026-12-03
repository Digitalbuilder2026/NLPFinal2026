# R1 — nltk-expert reviews data-engineer W1
Verdict: **approve with fixes** (no blockers). 30 tests pass; sample valid (3×3000, NFC, unique ids).

| # | sev | file | finding | fix |
|---|---|---|---|---|
| 1 | major | scripts/data/phrases_seed.json | many seed keywords unrelated to phrase ("front desk" for "I lost my passport"; reused for 10 phrases) | keyword that names the phrase's topic, or `[]` → curated |
| 2 | major | DATASETS.md, sample_reviews.py | corpus has no punctuation/apostrophes; contractions split ("wasn t") → VADER misses negation | document; restore contractions in clean_text |
| 3 | minor | sample_reviews.py:51 | placeholders miss "no complaints", "nil", "nothing really"… | extend exact-match PLACEHOLDERS |
| 4 | minor | sample_reviews.py:187 | is_current ignores cleaning logic changes | add cleaning_version to params |
| 5 | minor | phrases_seed.json | keywords are stopword-filtered bigrams (undocumented); "sorry" unigram; "wi fi" | document; replace "sorry"; add variants |
| 6 | minor | fetch_tatoeba.py:44 | layout verified OK (4 TSV cols); splitlines() breaks on U+2028; empty parse not marked skipped | split("\n"); min-pairs check |
| 7 | minor | fetch_tatoeba.py:89 | no revision pin; dedupe EN side only | pin sha f337793b…; dedupe target side |
| 8 | minor | sample_reviews.py:21 | HF_HUB_DISABLE_XET set late; broad except | export in build script; narrow except |
| 9 | info | phrases_seed.json | hyphenated tokens, centre/center | none |
