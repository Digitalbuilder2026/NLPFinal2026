---
name: git-github-workflow
description: "Team git workflow: feature branches per agent task, small PRs, review by an agent that shares the skill, ORC merges to main, Netlify deploys main. Use when committing, branching or opening PRs."
metadata:
  roster-code: F7
  owners: [orchestrator, netlify-build-engineer]
  shared-with: [nltk-expert, spacy-expert, data-engineer, mt-engineer, pyodide-engineer, frontend-engineer, qa-engineer, evaluation-analyst]
---

# Git/GitHub workflow (F7)

**Owner (accountable):** `orchestrator`, `netlify-build-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `mt-engineer`, `pyodide-engineer`, `frontend-engineer`, `qa-engineer`, `evaluation-analyst`

- Branch per task: `<agent>/<short-task>`; small, focused commits with clear messages.
- Never commit secrets (HF_TOKEN lives in Netlify env vars only) or generated large assets (`web/public/models`, `pyodide`, `nltk_data`, `data` are build outputs → .gitignore).
- PR review by at least one agent that shares the skill (see docs/expert-roster.md); ORC merges.
- Netlify builds deploy previews for PRs and production from `main`.
