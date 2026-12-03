---
name: handoff-documentation
description: "Document what each agent produces and consumes (files, schemas, commands) and write clear handoff notes. Use when finishing a task or passing work to another agent."
metadata:
  roster-code: G5
  owners: [orchestrator, meta-agent]
  shared-with: [nltk-expert, spacy-expert, data-engineer, mt-engineer, pyodide-engineer, frontend-engineer, netlify-build-engineer, qa-engineer, evaluation-analyst]
---

# Handoff and interface documentation (G5)

**Owner (accountable):** `orchestrator`, `meta-agent`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `mt-engineer`, `pyodide-engineer`, `frontend-engineer`, `netlify-build-engineer`, `qa-engineer`, `evaluation-analyst`

- Every finished task ends with a handoff note: what changed, files produced, how to run/verify, open issues, next owner.
- Producer/consumer table lives in docs/expert-roster.md ("What each agent owns").
- Link files by repo-relative path; never paste large outputs.
- Keep notes short enough to read in a minute.
