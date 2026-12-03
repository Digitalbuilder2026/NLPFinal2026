---
name: agent-output-auditing
description: "Audit agent outputs against a rubric, run retros, and turn findings into prompt/skill/knowledge changes or roster changes. Use at milestones or when an agent's output is wrong."
metadata:
  roster-code: G4
  owners: [meta-agent]
  shared-with: [orchestrator, qa-engineer]
---

# Agent output auditing (G4)

**Owner (accountable):** `meta-agent`
**Shared with (working competence):** `orchestrator`, `qa-engineer`

- Rubric: correct vs. docs, follows doc 07, read its knowledge folder, cited sources, produced the contracted files, tests pass.
- Log findings in `knowledge/meta-agent/audit-log.md` with date, agent, issue, fix.
- Fix the smallest thing: knowledge note → skill → agent prompt → roster.
- Record roster changes in `docs/expert-roster.md` and `docs/agent-brains.md`.
- Reference: `knowledge/meta-agent/03-quality-rubric.md`
