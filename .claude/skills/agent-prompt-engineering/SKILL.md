---
name: agent-prompt-engineering
description: "Write and maintain Claude Code subagent files (.claude/agents) and skills (.claude/skills/<name>/SKILL.md): frontmatter fields, descriptions that trigger delegation, tool scopes, preloaded skills. Use when creating or editing an agent or skill."
metadata:
  roster-code: G3
  owners: [meta-agent]
  shared-with: [orchestrator]
---

# Agent prompt and role engineering (G3)

**Owner (accountable):** `meta-agent`
**Shared with (working competence):** `orchestrator`

- Subagent file: YAML frontmatter (`name`, `description` required; `tools`, `model`, `skills`, `color`, ...) + Markdown body = system prompt.
- `skills:` preloads full skill content at startup (first 32 names). Keep skills short; detail goes in knowledge files.
- Skill: `.claude/skills/<name>/SKILL.md`, `description` first (≤1,536 chars with when_to_use), keep SKILL.md < 500 lines.
- Descriptions say WHEN to use the agent/skill; bodies say WHAT to do, concisely.
- Reference: `knowledge/meta-agent/01-subagents-reference.md`, `02-skills-reference.md`
