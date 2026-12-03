---
name: classification-metrics
description: "Accuracy, precision/recall/F1, confusion matrix and classification report (scikit-learn) for VADER vs. review labels. Use when evaluating sentiment."
metadata:
  roster-code: C2
  owners: [evaluation-analyst]
  shared-with: [nltk-expert]
---

# Classification metrics (C2)

**Owner (accountable):** `evaluation-analyst`
**Shared with (working competence):** `nltk-expert`

- Gold labels: 515K `Positive_Review` → pos, `Negative_Review` → neg; optional graded `Reviewer_Score`.
- Predictions: VADER compound with ±0.05 thresholds (neutral counts as an error for binary gold, report both views).
- `accuracy_score`, `confusion_matrix(y_true, y_pred, labels=[...])`, `classification_report(y_true, y_pred, target_names=...)`.
- Report class balance and sample size; store results in `eval.json`.
- Reference: `knowledge/evaluation-analyst/02-sklearn-metrics.md` · https://scikit-learn.org/stable/modules/model_evaluation.html
