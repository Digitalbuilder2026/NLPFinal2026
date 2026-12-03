---
name: noun-chunks-dependency-parsing
description: "spaCy doc.noun_chunks, dependency labels (token.dep_, head, children), Matcher fallbacks and amod/acomp aspect pairs. Use for phrase extraction, sentence-type detection and aspect sentiment."
metadata:
  roster-code: A8
  owners: [spacy-expert]
  shared-with: [evaluation-analyst]
---

# Noun chunks and dependency parsing (A8)

**Owner (accountable):** `spacy-expert`
**Shared with (working competence):** `evaluation-analyst`

- `for chunk in doc.noun_chunks: chunk.text, chunk.root.text, chunk.root.dep_, chunk.root.head.text`.
- Navigate: `token.dep_`, `token.head`, `token.children`, `token.subtree`.
- Noun chunks need a language syntax iterator; if a language raises an error, fall back to a `Matcher` pattern (DET? ADJ* NOUN+). Verify Italian in the installed version.
- Sentence type: root VERB with no `nsubj` → imperative; `?` or wh-word `advmod`/`attr` → question.
- Aspect pairs: (noun, adjective) via `amod` or `acomp`/`attr` → score with VADER for Insights ("dirty bathroom").
- Reference: `knowledge/spacy-expert/03-noun-chunks-parsing.md` · https://spacy.io/usage/linguistic-features#noun-chunks
