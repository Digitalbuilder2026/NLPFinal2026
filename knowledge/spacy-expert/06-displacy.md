# displaCy visualizers (static SVG)

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/visualizers
- https://spacy.io/api/top-level#displacy

```python
from spacy import displacy
svg = displacy.render(doc, style="dep", jupyter=False,
                      options={"compact": True, "bg": "#ffffff", "color": "#111111", "font": "Source Sans Pro"})
Path("web/public/data/svg/p001.svg").write_text(svg, encoding="utf-8")
html = displacy.render(doc, style="ent", jupyter=False, options={"ents": ["GPE","LOC","FAC"], "colors": {"FAC": "#fde68a"}})
```
- `style="dep"` returns SVG markup. `style="ent"` and `style="span"` return HTML.
- Long texts: render `list(doc.sents)` to get one diagram per sentence.
- `displacy.serve()` starts a web server. **Never use it in the build.**
- Other dep options: `collapse_punct`, `collapse_phrases`, `distance`, `arrow_stroke`, `word_spacing`, `offset_x`.
- Project: one SVG per phrasebook entry (`svg/<id>.svg`), English source sentence only; keep compact mode to save space.
