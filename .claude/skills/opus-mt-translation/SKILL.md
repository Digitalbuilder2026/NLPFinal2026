---
name: opus-mt-translation
description: "Helsinki-NLP OPUS-MT MarianMT models for EN<->ES/IT/FR: Python transformers at build time and Xenova ONNX models in the browser. Use for anything about the six translation directions."
metadata:
  roster-code: A10
  owners: [mt-engineer]
  shared-with: [nltk-expert, spacy-expert, evaluation-analyst]
---

# OPUS-MT / MarianMT translation (A10)

**Owner (accountable):** `mt-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `evaluation-analyst`

- Directions: `Helsinki-NLP/opus-mt-{en-es,es-en,en-it,it-en,en-fr,fr-en}` (Apache-2.0, ~75M params). Browser ONNX: `Xenova/opus-mt-...` (same six exist).
- Python: `MarianTokenizer` + `MarianMTModel.from_pretrained(name)`; `tokenizer(texts, return_tensors="pt", padding=True, truncation=True)`; `model.generate(**inputs)`; `batch_decode(..., skip_special_tokens=True)`. Max length 512 tokens.
- Translate one sentence at a time (split with NLTK).
- Entity placeholders `XENT0X` must survive MT: test 20 sentences per direction; fall back to highlight-only if not.
- Reference: `knowledge/mt-engineer/01-opus-mt-models.md`, `02-marianmt-python.md` · https://huggingface.co/docs/transformers/model_doc/marian
