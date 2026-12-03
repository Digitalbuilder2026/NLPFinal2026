# Claude Code subagents reference

**Sources (official docs, retrieved Dec 2026):**
- https://code.claude.com/docs/en/sub-agents

## Files and scopes
- Project subagents: `.claude/agents/<name>.md` (checked into git). User: `~/.claude/agents/`. Higher-priority locations win on name clashes (managed > CLI flag > project > user > plugin).
- Format: YAML frontmatter (must start on line 1) + Markdown body. **The body is the subagent's system prompt.** Subagents do not get the full Claude Code system prompt.
- Files are loaded at session start; restart the session (or use `/agents`) after adding files by hand.

## Frontmatter fields
| Field | Notes |
|---|---|
| `name` (req.) | unique id; lowercase + hyphens |
| `description` (req.) | when Claude should delegate; "use proactively" encourages auto-delegation |
| `tools` / `disallowedTools` | allowlist / denylist; omitted `tools` = inherit all. `Agent(a,b)` restricts which subagents can be spawned (main-thread agents only) |
| `model` | `sonnet`, `opus`, `haiku`, full model ID, or `inherit` (default) |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan` |
| `maxTurns` | cap on agentic turns |
| `skills` | skill names whose **full content is injected at startup** (not just made available) |
| `mcpServers`, `hooks` | scoped MCP servers / lifecycle hooks |
| `memory` | `user`, `project` or `local` persistent memory dir |
| `background`, `effort`, `isolation: worktree`, `color`, `initialPrompt` | misc |

## Behaviour
- Each subagent runs in its own context window; only its final message returns to the caller.
- Subagents **cannot spawn subagents**. Chain them from the main conversation, or run an agent as the main thread (`claude --agent orchestrator`) so it can use the Agent tool.
- Invoke explicitly: "Use the spacy-expert subagent to …" or `@agent-spacy-expert`; or let Claude delegate based on `description`.
- CLAUDE.md is loaded for subagents too unless `omitClaudeMd: true`.
