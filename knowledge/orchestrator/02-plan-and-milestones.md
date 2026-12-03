# Plan and milestones

**Sources (official docs, retrieved Dec 2026):**
- docs/07-all-netlify-exam-architecture.md

| Milestone | Tasks (owner) | Exit test |
|---|---|---|
| M0 Contracts | JSON schemas (DATA, ORC approve); repo skeleton + netlify.toml (BUILD) | Schemas merged; empty site deploys |
| M1 Week-1 spikes | One ONNX pair on Netlify (MT+BUILD); Pyodide self-hosted + NLTK in worker (PYO); placeholder survival (MT); full-build timing (BUILD) | Each spike has a go/fallback decision |
| M2 Build data | Sampling (DATA); NLTK stats/VADER (NLTK); spaCy outputs (SPACY); phrasebook MT (MT) | All data JSON validate (QA) |
| M3 Runtime | Worker API (PYO); translator + masking (MT); pages (FE) | Translate works for 6 directions locally |
| M4 Evaluation | E1–E4 (EVAL) | `eval.json` complete |
| M5 Release | E2E + network audit (QA); report (EVAL); retro (META) | Definition of done 1–5 met |
