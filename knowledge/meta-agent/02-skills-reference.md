# Claude Code skills reference

**Sources (official docs, retrieved Dec 2026):**
- https://code.claude.com/docs/en/skills

## Files
- Project skills: `.claude/skills/<skill-name>/SKILL.md` (+ optional supporting files referenced from SKILL.md). Personal: `~/.claude/skills/`.
- SKILL.md = YAML frontmatter + Markdown instructions. Keep SKILL.md under ~500 lines; move detail to supporting files.
## Frontmatter
| Field | Notes |
|---|---|
| `name` | lowercase letters, numbers, hyphens; defaults to folder name; becomes `/name` |
| `description` | what + when; Claude uses it to decide when to load the skill. `description` + `when_to_use` are truncated at 1,536 chars in the listing |
| `when_to_use`, `argument-hint`, `arguments` | extra trigger text / args (`$ARGUMENTS`, `$0`) |
| `disable-model-invocation: true` | only the user can invoke; **also prevents preloading into subagents** — do not use for team skills |
| `user-invocable: false` | hide from the `/` menu (Claude can still use it) |
| `allowed-tools` / `disallowed-tools` | tool rules while the skill is active |
| `model`, `effort`, `context: fork`, `agent` | run settings; `context: fork` runs the skill in a subagent |
| `paths`, `hooks`, `shell`, `metadata`, `license`, `compatibility` | misc |
## Skills + subagents
- A subagent's `skills:` list preloads the full skill text into its context at startup (up to the first 32 skills).
- Do not name a skill folder `synced` or `anthropic-skills`.
