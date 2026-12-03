# Experiment designs

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md (Evaluation)
- knowledge/mt-engineer/05-entity-masking-and-phrases.md

## E1 — Translation quality
- 6 directions × (~200 Tatoeba pairs + ~50 traveler phrases). Metric: corpus BLEU (+ chrF). Fixed seed and model revisions.
## E2 — VADER vs. review labels
- Sample 1,000 positive + 1,000 negative fields across the three cities (balanced). Metrics: accuracy, confusion matrix, macro-F1. Error analysis: 20 misclassified examples by type (sarcasm, mixed, short "nothing").
## E3 — Entity-masking ablation
- Hypothesis: gazetteer masking raises entity preservation without hurting BLEU.
- Test set: ≥ 50 sentences per EN→X direction with ≥ 1 gazetteer entity (template + real names).
- Conditions: A = no masking; B = masking. Same sentences, same model.
- Metrics: entity exact-match rate in output, placeholder corruption count, BLEU vs. references (if available) or back-translation check.
- Report raw counts and %, plus examples where masking helped or hurt.
## E4 — Gazetteer coverage (spaCy)
- Recall of the gazetteer on a hand-labeled list of 100 landmark mentions; with vs. without EntityRuler.
