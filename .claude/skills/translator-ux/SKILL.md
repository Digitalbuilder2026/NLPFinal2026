---
name: translator-ux
description: "UX for the Translate page: direction picker, input limits, sentence-aligned output, analysis panel (tokens, VADER, entities, lemmas), tone warning, loading states. Use when designing or changing the Translate UI."
metadata:
  roster-code: E2
  owners: [frontend-engineer]
  shared-with: []
---

# Translator UX (E2)

**Owner (accountable):** `frontend-engineer`
**Shared with (working competence):** none

- Direction picker with all six pairs and a swap button; remember last choice (localStorage, wrapped in try/catch).
- Input limit (e.g. 500 chars) with counter; translate on button press, not on every keystroke.
- Output aligned by sentence; protected entities highlighted; copy button.
- Analysis panel: sentences, tokens, VADER (with "scored on English translation" note for ES/IT/FR), word breakdown from lemmas JSON.
- Tone warning when compound ≤ -0.5 with a polite alternative from the phrasebook.
- Reference: `knowledge/frontend-engineer/03-pages-spec.md`
