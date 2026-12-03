# R4 — mt-engineer reviews spacy-expert W1 (gazetteer/patterns) + evaluation-analyst traveler_pairs
Verdict: **approve with fixes**. 55 tests pass. Test set structurally sound (NFC, ¿?, FR spacing). Orchestrator decision on #2: descriptive names with translatable nouns → `mask:false` (highlight only); no contract change.

| # | sev | file | finding | fix | owner |
|---|---|---|---|---|---|
| 1 | major | entity_patterns.json | `La Scala` masks Italian "la scala" (stairs); `Monumentale` is an adjective | drop bare La Scala (keep Teatro alla Scala…); Monumentale mask:false | SPACY |
| 2 | major | entity_patterns.json / build_gazetteer_entries | ~64 descriptive EN names (Eiffel Tower, Barcelona Airport, Gothic Quarter…) frozen in English | mask:false for names with translatable common nouns; mask proper cores | SPACY |
| 3 | major | sample_reviews.py / dataset HOTEL | ~96 hotel names with accents dropped upstream (`H tel`, `Op ra`) | repair or drop; stopgap filter in gazetteer | DATA (+SPACY) |
| 4 | major | spacy_part.py:371-379 | HOTEL masked unfiltered: `Le A`, `Vice Versa`, fragments, generic-word names | len/token/count filter; stoplist; mask:false for common-word names | SPACY |
| 5 | minor | NER ORG | `XL`, `GM`, `TLC`, `CNN`, `Agatha` masked | raise min count; ORG len≥4 | SPACY |
| 6 | major | patterns / masking.py / entities.js | curly apostrophe U+2019 not matched (`Musée d’Orsay`) | map ’→' in matching copy, keep offsets | MT |
| 7 | minor | entity_patterns.json | missing `Charles-de-Gaulle`, `Plaza Cataluña`, Picasso Museum variants, ES/IT/FR exonyms | add (exonyms mask:false) | SPACY |
| 8 | minor | BRAND canonical | canonical mixes variants with parent groups | variants only | SPACY |
| 9 | minor | patterns | `Hotel Una`, `Bastille` ambiguous | optional mask:false | SPACY |
| 10 | minor | lemmas_*.json | still fixtures | re-review after full build | — |
| L1–L11 | major/minor | scripts/eval/traveler_pairs.json | `della RER`→`del RER`; missing articles before Gare…/Casa Batlló; La Cène casing; EN comma splice | apply corrections; add ES-source entity sentences to reach ≥50 masked hits per direction | EVAL |
