---
name: data-visualization
description: "Charts for the Insights and Evaluation pages (bar charts of collocations, per-city comparisons, confusion matrix heatmap, BLEU per direction). Use when building any chart."
metadata:
  roster-code: E3
  owners: [frontend-engineer]
  shared-with: [evaluation-analyst]
---

# Data visualization (E3)

**Owner (accountable):** `frontend-engineer`
**Shared with (working competence):** `evaluation-analyst`

- Prefer simple bar charts and tables; label axes and units; sort bars by value.
- Confusion matrix as a labelled grid with counts and row percentages.
- Color is never the only signal; provide a data table fallback for each chart.
- Use a self-hosted chart library bundled by Vite (no CDN script tags).
- Reference: `knowledge/frontend-engineer/04-charts-and-a11y.md`
