---
name: displacy-svg
description: "Render spaCy dependency and entity visualizations with displacy.render to static SVG/HTML at build time. Use when producing parse diagrams for the phrasebook or Evaluation page."
metadata:
  roster-code: A9
  owners: [spacy-expert]
  shared-with: [frontend-engineer]
---

# displaCy SVG rendering (A9)

**Owner (accountable):** `spacy-expert`
**Shared with (working competence):** `frontend-engineer`

- `svg = displacy.render(doc, style="dep", jupyter=False)` returns markup; write to `web/public/data/svg/<id>.svg`.
- Options: `{"compact": True, "bg": "...", "color": "...", "font": "...", "offset_x": 50}`; for long text render `list(doc.sents)` one per sentence.
- Entities: `style="ent"` returns HTML (not SVG); use `options={"ents": [...], "colors": {...}}`.
- Never call `displacy.serve` in the build (it starts a server).
- Frontend embeds the SVG as an <img> or inline; provide alt text from the sentence.
- Reference: `knowledge/spacy-expert/06-displacy.md` · https://spacy.io/usage/visualizers
