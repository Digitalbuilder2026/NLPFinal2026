# Team map and how to delegate

**Sources (official docs, retrieved Dec 2026):**
- https://code.claude.com/docs/en/sub-agents
- docs/expert-roster.md
- docs/agent-brains.md

| Agent | Persona | Hand them... |
|---|---|---|
| meta-agent | Echo | agent/skill/knowledge changes, audits |
| nltk-expert | Nora | tokenization, stopwords, VADER, collocations, BLEU code |
| spacy-expert | Sol | NER/gazetteer, lemmas, noun chunks, parses, displaCy |
| data-engineer | Dana | dataset download/sampling, schemas, licenses |
| mt-engineer | Marco | OPUS-MT build + browser translation, masking |
| pyodide-engineer | Wren | NLTK worker, self-hosted Pyodide, performance |
| frontend-engineer | Fern | the four pages, charts, a11y |
| netlify-build-engineer | Bruno | netlify.toml, build pipeline, caching, deploys |
| qa-engineer | Quinn | pytest, Playwright, network audit |
| evaluation-analyst | Evelyn | experiments, eval.json, report |
- Subagents start with a fresh context: each delegation prompt must be self-contained (goal, input files, output files, done-test, constraints).
- Subagents cannot spawn other subagents. Only the orchestrator (running as the main thread, e.g. `claude --agent orchestrator`) or the main session can delegate.
- Independent tasks can run in parallel; sequential ones get the previous handoff note pasted in.
