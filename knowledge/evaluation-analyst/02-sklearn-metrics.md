# Classification metrics (scikit-learn)

**Sources (official docs, retrieved Dec 2026):**
- https://scikit-learn.org/stable/modules/model_evaluation.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.classification_report.html

```python
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report, f1_score
labels = ["neg", "neu", "pos"]
accuracy_score(y_true, y_pred)
confusion_matrix(y_true, y_pred, labels=labels)          # rows = true, cols = predicted
classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)
f1_score(y_true, y_pred, average="macro")
```
- `confusion_matrix(..., normalize="true")` gives row percentages.
- Gold labels have no "neu" class (texts come from Positive_/Negative_Review), so report: (a) 3-way predictions vs. 2-way gold (neutral = miss), and (b) binary by sign of compound.
- Also report class balance, n, and macro-F1 (accuracy alone hides imbalance).
- scikit-learn is a **build-time** dependency only.
