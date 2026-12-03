---
name: romance-language-awareness
description: "Practical knowledge of Spanish, Italian and French for a traveler translator: formal address (usted/Lei/vous), accents and Unicode, tokenization quirks, gendered agreement. Use when checking translations, test phrases or UI strings."
metadata:
  roster-code: A11
  owners: [mt-engineer]
  shared-with: [nltk-expert, spacy-expert, data-engineer, qa-engineer, evaluation-analyst]
---

# Spanish/Italian/French awareness (A11)

**Owner (accountable):** `mt-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `qa-engineer`, `evaluation-analyst`

- Formal "you": ES `usted`, IT `Lei`, FR `vous`; traveler phrases should default to polite forms.
- Keep accents and NFC-normalize text (é vs e+◌́). Never ASCII-fold user-visible text.
- Clitics and elision: FR `l'hôtel`, `j'ai`; IT `dell'albergo`; ES `¿ ... ?` and `¡ ... !` inverted marks.
- Gender/number agreement errors are common MT failure modes; include them in test phrases.
- Model license note: it_core_news_sm is non-commercial (fine for class use).
- Reference: `knowledge/mt-engineer/05-entity-masking-and-phrases.md`
