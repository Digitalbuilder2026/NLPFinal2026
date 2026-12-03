# Agent output quality rubric

**Sources (official docs, retrieved Dec 2026):**
- docs/expert-roster.md
- docs/07-all-netlify-exam-architecture.md

Score each agent output 0–2 on each line (max 14):
1. Started with `Knowledge read: …` and actually used the notes.
2. Correct according to the official docs (links cited).
3. Complies with doc 07 (no outside servers, Python only at build/Pyodide).
4. Produced exactly the contracted files/outputs, schema-valid.
5. Tests written or run (or a clear reason why not).
6. Handoff note complete (changed files, verify steps, open issues, next owner).
7. Scope discipline (did not edit files owned by others without asking).
- < 10 → open an improvement item: knowledge note, skill text, prompt, or roster change (smallest fix first).
