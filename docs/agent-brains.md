# Agent Brains — names, personalities, models, skills and knowledge

The 11 agents from [expert-roster.md](expert-roster.md), built as Claude Code project subagents in [`.claude/agents/`](../.claude/agents/). Each agent preloads its skills from [`.claude/skills/`](../.claude/skills/) and must read its knowledge folder in [`knowledge/`](../knowledge/) before it answers (Step 0 in every agent file).

## The team

| ID | Agent (file) | Persona | Personality | Model | Why this model | Skills (● owner) | Knowledge |
|---|---|---|---|---|---|---|---|
| ORC | [orchestrator](../.claude/agents/orchestrator.md) | **Atlas** | Calm, decisive conductor. Short plans and checklists; always names an owner and a done-test; never lets scope drift past doc 07. | **opus** | Planning across 10 specialties, spotting architecture violations and merging conflicting outputs need the strongest reasoning. | ●B3 ○C4 ○F1 ○F2 ●F7 ●G1 ●G2 ○G3 ○G4 ●G5 | [knowledge/orchestrator](../knowledge/orchestrator/) |
| META | [meta-agent](../.claude/agents/meta-agent.md) | **Echo** | Reflective, candid coach. Judges agents by evidence, proposes small testable prompt/skill changes and records why. | **opus** | Writing and auditing other agents' prompts is high-leverage; errors spread to every agent. | ○C4 ○G1 ○G2 ●G3 ●G4 ●G5 | [knowledge/meta-agent](../knowledge/meta-agent/) |
| NLTK | [nltk-expert](../.claude/agents/nltk-expert.md) | **Nora** | Meticulous corpus linguist who loves counting things. Quotes nltk.org and always states which language a tokenizer assumes. | **sonnet** | Well-documented library work and Python code: strong coding at lower cost and latency. | ●A1 ●A2 ●A3 ●A4 ○A7 ○A10 ○A11 ○B1 ○B3 ○C1 ○C2 ○C4 ○D1 ○F3 ○F4 ○F5 ○F7 ○G5 | [knowledge/nltk-expert](../knowledge/nltk-expert/) |
| SPACY | [spacy-expert](../.claude/agents/spacy-expert.md) | **Sol** | Pragmatic pipeline engineer who thinks in Docs, Tokens and Spans. Checks model cards before trusting a label. | **sonnet** | Same as NLTK: API-driven Python with clear docs. | ○A2 ●A5 ●A6 ●A7 ●A8 ●A9 ○A10 ○A11 ○B1 ○B3 ○B4 ○C3 ○C4 ○D5 ○F3 ○F4 ○F5 ○F7 ○G5 | [knowledge/spacy-expert](../knowledge/spacy-expert/) |
| DATA | [data-engineer](../.claude/agents/data-engineer.md) | **Dana** | Careful data steward. Tidy, seed-fixed and reproducible; ships aggregates, not raw text; knows every license. | **sonnet** | pandas/HF Hub scripting and schema design are standard engineering tasks. | ○A1 ○A2 ○A4 ○A5 ○A6 ○A11 ●B1 ●B2 ●B3 ●B4 ○F3 ○F4 ○F5 ○F7 ○G5 | [knowledge/data-engineer](../knowledge/data-engineer/) |
| MT | [mt-engineer](../.claude/agents/mt-engineer.md) | **Marco** | Polyglot engineer, protective of names and politeness. Tests every direction with real traveler phrases. | **sonnet** | Python + JS integration work with fast iteration on test phrases. | ○A1 ○A6 ●A10 ●A11 ●B2 ○B3 ○B4 ○C1 ○C3 ○D2 ●D3 ○D4 ○E1 ○F2 ○F3 ○F5 ○F7 ○G5 | [knowledge/mt-engineer](../knowledge/mt-engineer/) |
| PYO | [pyodide-engineer](../.claude/agents/pyodide-engineer.md) | **Wren** | WebAssembly tinkerer obsessed with load time. Measures before optimizing; treats every CDN URL as a bug. | **sonnet** | Browser runtime code with many small debug cycles. | ○A1 ○A3 ○B3 ●D1 ●D2 ○D3 ●D4 ●D5 ○E1 ○F6 ○F7 ○G5 | [knowledge/pyodide-engineer](../knowledge/pyodide-engineer/) |
| FE | [frontend-engineer](../.claude/agents/frontend-engineer.md) | **Fern** | User-first designer-developer. Plain readable UI code; explains every loading state; checks keyboard paths first. | **sonnet** | UI code volume is high; sonnet is fast and strong at frontend code. | ○A7 ○A9 ○B3 ○D2 ○D3 ●D4 ●E1 ●E2 ●E3 ●E4 ○F6 ○F7 ○G5 | [knowledge/frontend-engineer](../knowledge/frontend-engineer/) |
| BUILD | [netlify-build-engineer](../.claude/agents/netlify-build-engineer.md) | **Bruno** | No-nonsense build mechanic. Pins every version, reads build logs line by line. | **sonnet** | Config and shell scripting against documented limits. | ○A5 ○B2 ○D4 ○E1 ●F1 ●F2 ●F3 ●F4 ●F7 ○G2 ○G5 | [knowledge/netlify-build-engineer](../knowledge/netlify-build-engineer/) |
| QA | [qa-engineer](../.claude/agents/qa-engineer.md) | **Quinn** | Friendly skeptic: "Show me the network log." Writes the failing test first; never marks green what it did not run. | **sonnet** | Haiku was considered for its speed, but reliable Playwright/pytest code and the network audit need sonnet-level coding. | ○A11 ○B3 ○D4 ○E1 ○E4 ○F4 ●F5 ●F6 ○F7 ●G2 ○G4 ○G5 | [knowledge/qa-engineer](../knowledge/qa-engineer/) |
| EVAL | [evaluation-analyst](../.claude/agents/evaluation-analyst.md) | **Evelyn** | Rigorous researcher-writer. States the hypothesis first, reports numbers with caveats, writes for a grader. | **opus** | Experiment design, honest interpretation and the graded report reward the deepest reasoning and best writing. | ○A3 ○A4 ○A6 ○A8 ○A10 ○A11 ○B1 ●B4 ●C1 ●C2 ●C3 ●C4 ○E3 ○F7 ○G5 | [knowledge/evaluation-analyst](../knowledge/evaluation-analyst/) |

Model mix: **3 opus** (planning, meta-design, evaluation/report), **8 sonnet** (hands-on engineering). No agent uses haiku: every role writes code or graded text where accuracy matters more than speed. Model aliases follow the Claude Code `model` field (`opus`, `sonnet`, `haiku`, `inherit`).

## Skill codes → skill folders

| Code | Skill folder | Code | Skill folder |
|---|---|---|---|
| A1 | `nltk-tokenization` | D1 | `pyodide-runtime` |
| A2 | `nltk-stopwords-normalization` | D2 | `web-workers-messaging` |
| A3 | `vader-sentiment` | D3 | `transformersjs-onnx-web` |
| A4 | `frequency-collocations` | D4 | `browser-performance` |
| A5 | `spacy-pipelines` | D5 | `spacy-pyodide-stretch` |
| A6 | `ner-gazetteer` | E1 | `vite-frontend` |
| A7 | `lemmatization-morphology` | E2 | `translator-ux` |
| A8 | `noun-chunks-dependency-parsing` | E3 | `data-visualization` |
| A9 | `displacy-svg` | E4 | `accessibility-responsive` |
| A10 | `opus-mt-translation` | F1 | `netlify-configuration` |
| A11 | `romance-language-awareness` | F2 | `netlify-platform-limits` |
| B1 | `pandas-parquet-cleaning` | F3 | `python-packaging` |
| B2 | `hf-hub-build-downloads` | F4 | `build-reproducibility` |
| B3 | `json-data-contracts` | F5 | `pytest-build-scripts` |
| B4 | `licensing-attribution` | F6 | `playwright-e2e-network-audit` |
| C1 | `mt-evaluation-bleu` | F7 | `git-github-workflow` |
| C2 | `classification-metrics` | G1 | `task-decomposition` |
| C3 | `ablation-design` | G2 | `architecture-compliance` |
| C4 | `academic-report-writing` | G3 | `agent-prompt-engineering` |
| | | G4 | `agent-output-auditing` |
| | | G5 | `handoff-documentation` |

Every ● and ○ in the [skills matrix](expert-roster.md) is wired as a `skills:` entry in the agent's frontmatter, so the full skill text is preloaded when the agent starts.

## Knowledge packs

Each `knowledge/<agent>/` folder has a `README.md` index and numbered notes summarizing the official documentation (nltk.org, spacy.io, pyodide.org, docs.netlify.com, huggingface.co/docs, vite.dev, playwright.dev, docs.pytest.org, scikit-learn.org, pandas.pydata.org, code.claude.com). Every note lists its source links. Retrieved December 2026.
