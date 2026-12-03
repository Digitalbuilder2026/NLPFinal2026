# R5 — spacy-expert reviews mt-engineer masking + data-engineer composer
Verdict: **approve with fixes**. Masking algorithm correct with Python/JS parity (29 + 27 cases, 16 probes identical). spacy_part use in build_nlp correct. Gazetteer data needs changes before the ablation.

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | gazetteer HOTEL (spacy_part.py:366-379) | mojibake hotel names (`H tel`, `Op ra`, `Vend me`) | repair table or drop | SPACY (+DATA) |
| 2 | major | spacy_part / entity_patterns | generic/ambiguous masked: Campanile, Monumentale, Adagio, Mercure, Ibis, Pullman, Italo; single-token/common-word HOTEL names | mask:false; HOTEL ≥2 tokens or count ≥3 | SPACY |
| 3 | major | NER entries | ORG/FAC default mask:true lets `Wireless`, `Dome`, `GM` through | NER ORG/FAC mask:false by default; extend GENERIC_NER | SPACY |
| 4 | major | masking / gazetteer | exonym names restored verbatim (Eiffel Tower in ES output) | mask only cross-language invariant names (same decision as R4 #2) | SPACY |
| 5 | major | masking | case-insensitive matching of generic phrases | fix via data (1–4) | SPACY |
| 6 | minor | masking.py:56, entities.js:54 | no ’→' fold, no whitespace/NBSP fold | fold, keep offsets | MT |
| 7 | minor | masking_cases.json | missing edge cases (curly ', NBSP, literal XENT, ties, hyphen compounds, İ/ß, NFC length) | add shared cases | MT |
| 8 | minor | masking/entities/translator | spans are NFC offsets; UI highlights original | return NFC text or document | MT |
| 9 | info | masking | literal XENT in input handled by fallback | none | — |
| 10 | major | build_nlp.py:170,34 | stamp ignores versions/common.py/schemas; output check misses svg/ | add to stamp; check svg per entry | DATA |
| 11 | minor | build_nlp.py:96-100 | mask lookup misses canonical names; substring duplicate check | lookup canonical; word-boundary regex | DATA |
| 12 | minor | tests/test_build_nlp.py:45 | stamp test flaky (likely parallel rerun) | recheck in isolation; hash once | DATA |
| 13 | minor | build_nlp.py:123,130 | each phrase parsed twice | pass Doc (needs spacy_part param) | DATA/SPACY |
| 14 | minor | build_nlp.py:100-107 | NER templates ungrammatical ("Is Louvre far", "get to Eiffel Tower") | det field / per-subtype templates | DATA |
| 15 | pass | build_nlp.py | pipe batching, ruler before ner, displacy render, schema validation | — | — |
