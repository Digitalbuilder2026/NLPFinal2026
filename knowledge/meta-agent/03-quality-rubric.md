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
- Line 2 when docs hosts are blocked from the container (seen 2026-12-04: docs.netlify.com, www.nltk.org, onnxruntime.ai): "verified against installed package <name> <version>, <date>" counts as a citation if the claim is marked that way; re-check live later.
- Line 1 can only be scored from archived handoffs (first line `Knowledge read: …`). If handoffs were not archived, score lines 2–7 (max 12) and say so; then < 9/12 opens an improvement item.
- < 10 → open an improvement item: knowledge note, skill text, prompt, or roster change (smallest fix first).
