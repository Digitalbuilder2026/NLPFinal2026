---
name: ablation-design
description: "Design and run the entity-masking ablation (MT with vs. without spaCy-gazetteer masking) and similar controlled comparisons. Use when proving that an NLP component adds value."
metadata:
  roster-code: C3
  owners: [evaluation-analyst]
  shared-with: [spacy-expert, mt-engineer]
---

# Ablation design (C3)

**Owner (accountable):** `evaluation-analyst`
**Shared with (working competence):** `spacy-expert`, `mt-engineer`

- Hypothesis: masking named entities increases exact entity preservation without lowering BLEU.
- Test set: sentences containing gazetteer entities (≥ 50 per direction), same sentences in both conditions.
- Metrics: entity exact-match rate in output, BLEU, count of placeholder corruption.
- Change one variable only; fixed seeds and model revisions; report raw counts and percentages.
- Reference: `knowledge/evaluation-analyst/03-ablation-and-vader-design.md`
