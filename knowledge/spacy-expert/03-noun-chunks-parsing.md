# Noun chunks and dependency parsing

**Sources (official docs, retrieved Dec 2026):**
- https://spacy.io/usage/linguistic-features#noun-chunks
- https://spacy.io/usage/linguistic-features#navigating
- https://spacy.io/api/doc#noun_chunks
- https://spacy.io/api/token

## Noun chunks
```python
doc = nlp("Autonomous cars shift insurance liability toward manufacturers")
for chunk in doc.noun_chunks:
    print(chunk.text, chunk.root.text, chunk.root.dep_, chunk.root.head.text)
# Autonomous cars | cars | nsubj | shift ...
```
- Noun chunks are "base noun phrases": a noun plus the words describing it. They need the dependency parse and a language-specific syntax iterator. `Doc.noun_chunks` raises `NotImplementedError` if the language has none.
- Verify ES/IT/FR support in the pinned version. Fallback: `Matcher` pattern `[{"POS":"DET","OP":"?"},{"POS":"ADJ","OP":"*"},{"POS":{"IN":["NOUN","PROPN"]},"OP":"+"}]`.

## Dependency parse navigation
- `token.dep_` (relation), `token.head` (governor), `token.children`, `token.lefts/rights`, `token.subtree`, `token.ancestors`.
- Iterate from below (find heads) rather than above. Example from the docs: find verbs with an `nsubj` child.
- Sentence boundaries come from the parser: `doc.sents`.

## Project uses
- **Sentence type:** root `VERB` with no `nsubj`/`nsubjpass` child and no `?` → imperative ("Call a taxi"); `?` or wh-word → question.
- **Aspect pairs for Insights:** `(token.head.text, token.text)` where `token.dep_ == "amod"` (e.g., "dirty bathroom"), and `acomp`/`attr` on a copula ("the room was small"). Score them with VADER and aggregate.
- **Phrasebook parses:** store the root lemma and key chunks; render the SVG with displaCy.
