---
name: spacy-pyodide-stretch
description: "Experimental live spaCy in the browser via unofficial liu-nlp/spacy-pyodide wheels (spaCy 3.7.5, older Pyodide ABI). Use only for the optional stretch goal, never for core features."
metadata:
  roster-code: D5
  owners: [pyodide-engineer]
  shared-with: [spacy-expert]
---

# (Stretch) spaCy on Pyodide (D5)

**Owner (accountable):** `pyodide-engineer`
**Shared with (working competence):** `spacy-expert`

- spaCy is NOT in the official Pyodide package list; the only known wasm wheels are third-party (liu-nlp/spacy-pyodide: spacy 3.7.5, thinc, blis, cymem, preshed, murmurhash, srsly for pyodide_2024_0 / cp312).
- Requires an older Pyodide matching that ABI → separate worker, separate self-hosted Pyodide copy.
- Only `en_core_web_sm`; behind a feature flag labelled "experimental"; app must work fully without it.
- Get ORC approval before starting; time-box it.
- Reference: `knowledge/pyodide-engineer/06-spacy-stretch.md`
