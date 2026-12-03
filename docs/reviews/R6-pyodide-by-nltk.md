# R6 — nltk-expert reviews pyodide-engineer W1
Verdict: **approve with fixes**. Smoke test OK; nltk_data.zip 21 entries (4 languages), deterministic; wheels nltk+regex sha-checked; no CDN.

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | web/src/py/nlp_runtime.py (+ nltk_part.py) | Spanish ¿/¡ glued to words (`¿Dónde`), not alpha → no stopword/lemma match | split leading ¿ ¡ for es; parity + test | nltk-expert |
| 2 | major | nlp_runtime.py (+ nltk_part.py) | Punkt splits after `Mme.`, `Sr.` (it/fr) → names cut across MT calls | add abbrev_types per language (mme, mlle, m, dr, sr, sig, sra, av, p.m) + tests | nltk-expert |
| 3 | minor | nlp_runtime.py | elision inconsistency (`Dov'è` → Dov ' è; `can't` → ca n't) | document / add `dov` | nltk-expert |
| 4 | minor | web/src/nlp-worker.js:31-61 | progress only to first init caller | fan out or document | pyodide-engineer |
| 5 | minor | nlp-worker.js:17-18,52 | stale "tolerate absence" comment | update / fail build if missing | pyodide-engineer |
| 6 | minor | web/src/nlp-client.js:34-40 | no init timeout / messageerror handler | ~60 s timeout, reset worker | pyodide-engineer |
| 7 | minor | scripts/fetch_nltk_data.py:26 | NLTK_DATA with ":"-separated paths breaks | use first entry | pyodide-engineer |
| 8 | minor | scripts/fetch_pyodide.py:72-81 | 337 MB download, no retries | 2–3 retries w/ backoff; ensure .cache/pyodide cached | pyodide-engineer (+BUILD) |
| 9 | minor | tests/test_fetch_nltk_data.py | no pytest proves NLTK reads the zip | unpack to tmp_path, run tokenize/stopwords/VADER ×4 langs | pyodide-engineer |
| 10 | minor | tests/test_nlp_runtime.py | no 3.9.4 vs 3.10.4 parity check | parity test ~20 sentences | nltk-expert |
