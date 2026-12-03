# NLPFinal2026 — Traveler Translator (NLTK + spaCy, all on Netlify)

NLP final exam project: a text translator for English-speaking travelers, **EN↔ES, EN↔IT, EN↔FR**. It must use **both NLTK and spaCy** and is deployed **only on Netlify**.

## Binding architecture
[`docs/07-all-netlify-exam-architecture.md`](docs/07-all-netlify-exam-architecture.md) is the source of truth. Docs 01–06 are background.

- **spaCy at build time, NLTK at runtime, translation in the browser.**
- Netlify build (Python 3.12) runs NLTK + spaCy + MarianMT and writes JSON/SVG into `web/public/data/`, then Vite builds `web/dist`.
- Runtime is static files only: NLTK in **Pyodide** (Web Worker), translation with **Transformers.js** + OPUS-MT ONNX from `/models/`.
- **No outside servers at runtime.** No Netlify Functions, no Hugging Face API/Spaces, no CDNs. Pyodide and ONNX Runtime WASM are self-hosted. Downloads (pip, HF Hub, NLTK data) happen only in the build.
- Android/mobile packaging is out of scope.

## The agent team
11 project subagents in `.claude/agents/`, 40 skills in `.claude/skills/`, and one knowledge pack per agent in `knowledge/`. Names, personalities, models and skill wiring: [`docs/agent-brains.md`](docs/agent-brains.md). Roles and the skills matrix: [`docs/expert-roster.md`](docs/expert-roster.md).

| Agent | Persona | Model | Ask it about |
|---|---|---|---|
| `orchestrator` | Atlas | opus | planning, task assignment, merges, doc-07 compliance |
| `meta-agent` | Echo | opus | improving agents, skills and knowledge; audits |
| `nltk-expert` | Nora | sonnet | tokenizers, stopwords, VADER, FreqDist, collocations, BLEU |
| `spacy-expert` | Sol | sonnet | pipelines, NER/gazetteer, EntityRuler, lemmas, noun chunks, parsing, displaCy |
| `data-engineer` | Dana | sonnet | 515K reviews, Tatoeba, HF Hub downloads, JSON schemas, licenses |
| `mt-engineer` | Marco | sonnet | OPUS-MT, MarianMT, Transformers.js, entity masking |
| `pyodide-engineer` | Wren | sonnet | Pyodide worker, self-hosting, nltk_data, performance |
| `frontend-engineer` | Fern | sonnet | Vite app, the four pages, charts, accessibility |
| `netlify-build-engineer` | Bruno | sonnet | netlify.toml, build pipeline, Python/Node versions, caching, limits |
| `qa-engineer` | Quinn | sonnet | pytest, Playwright E2E, the no-outside-requests audit |
| `evaluation-analyst` | Evelyn | opus | BLEU, VADER metrics, masking ablation, the report |

### How to use them
- Ask by name: "Use the spacy-expert subagent to build the gazetteer", or mention `@agent-spacy-expert`. Claude also delegates automatically from each agent's `description`.
- Subagents cannot spawn other subagents. To let the orchestrator delegate to the team, run it as the main thread: `claude --agent orchestrator`.
- `/agents` lists and edits agents. Skills can also be run directly as `/<skill-name>`.

### Rules every agent follows
1. **Knowledge first:** before answering, read every file in `knowledge/<agent>/`, then this file and doc 07, and start the reply with `Knowledge read: …`.
2. Cite official docs for any API used. If a note is out of date, trust the live docs and update the note.
3. Follow the JSON contracts in doc 07 (`schemas/` once created). Contract changes need orchestrator approval.
4. Stay in your lane: change files you own (see `docs/expert-roster.md`); ask the owner otherwise.
5. Finish every task with a handoff note: what changed, files, how to verify, open issues, next owner.

## Repo layout
```
CLAUDE.md                 this file
docs/                     research, architecture (07), roster, agent brains
.claude/agents/           11 subagents
.claude/skills/<skill>/   40 skills (SKILL.md each)
knowledge/<agent>/        per-agent reference notes with source links
scripts/  web/  tests/    (to be built: see doc 07 repo layout)
```

## Git
- Work on a feature branch, open small PRs; the orchestrator merges to `main`. Netlify deploys `main`.
- Never commit secrets (`HF_TOKEN` lives only in Netlify build env vars) or generated assets under `web/public/{models,pyodide,nltk_data,ort,data}`.
