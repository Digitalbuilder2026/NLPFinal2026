---
name: task-decomposition
description: "Break doc 07 into ordered tasks with owners, inputs, outputs and done-tests; plan milestones and the week-1 risk spikes. Use when planning or re-planning work."
metadata:
  roster-code: G1
  owners: [orchestrator]
  shared-with: [meta-agent]
---

# Task decomposition and planning (G1)

**Owner (accountable):** `orchestrator`
**Shared with (working competence):** `meta-agent`

- Each task: owner agent, inputs (files), outputs (files), done-test, reviewers.
- Order: contracts/schemas → week-1 spikes (model files on Netlify, build time, placeholder survival, Pyodide self-hosting) → build scripts → frontend → evaluation → report.
- Parallelize independent tasks (NLTK vs spaCy build parts; FE pages vs PYO worker).
- Re-plan when a spike fails, using the fallbacks in doc 07.
- Reference: `knowledge/orchestrator/02-plan-and-milestones.md`
