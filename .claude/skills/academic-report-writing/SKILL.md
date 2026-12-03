---
name: academic-report-writing
description: "Write the exam report: problem, method, NLTK vs. spaCy roles, architecture, experiments, results, limitations, credits. Use when drafting the report or the Evaluation page copy."
metadata:
  roster-code: C4
  owners: [evaluation-analyst]
  shared-with: [orchestrator, meta-agent, nltk-expert, spacy-expert]
---

# Academic report writing (C4)

**Owner (accountable):** `evaluation-analyst`
**Shared with (working competence):** `orchestrator`, `meta-agent`, `nltk-expert`, `spacy-expert`

- Structure: Introduction → Use case → Architecture (doc 07) → NLTK methods → spaCy methods → Translation → Experiments → Results → Limitations → Credits.
- Every number must come from `eval.json` produced by the build; cite file and commit.
- State limitations plainly (VADER English-only, gazetteer coverage, Tatoeba contamination, sm-model accuracy).
- Plain language a grader can follow; define terms on first use.
- Reference: `knowledge/evaluation-analyst/04-report-outline.md`
