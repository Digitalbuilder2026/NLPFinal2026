# Entity masking and Romance-language checks

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md (Runtime request flow)
- docs/06-translation-models.md

## Masking algorithm (`web/src/entities.js`)
1. Load `gazetteer.json`; entries are sorted by length (desc).
2. Scan the input case-insensitively on word boundaries; longest match wins; no overlaps.
3. Replace match *i* with `XENT{i}X`; keep a map `i → original text`.
4. Translate; then replace each `XENT{i}X` (tolerate case changes and added spaces) with the original.
5. If a placeholder is missing or duplicated in the output → re-translate without masking and only highlight (fallback mode). Log it for the ablation.

## Placeholder-survival spike (week 1)
- 20 sentences per direction containing 1–2 entities. Pass if ≥ 95% placeholders survive exactly once.

## Romance-language test phrases (sample)
- Politeness: "Could you help me, please?" → ES `¿Podría ayudarme, por favor?` / IT `Potrebbe aiutarmi, per favore?` / FR `Pourriez-vous m'aider, s'il vous plaît ?`
- Elision/accents: "I'm at the hotel" → FR `Je suis à l'hôtel`; IT `Sono all'albergo / in hotel`.
- Gender agreement: "The room is small and dirty" → ES `La habitación es pequeña y sucia`.
- Inverted punctuation in ES output (`¿…?`, `¡…!`). French uses a space before `?` and `!`.
- Always NFC-normalize input (`text.normalize("NFC")`).
