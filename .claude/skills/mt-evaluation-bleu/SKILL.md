---
name: mt-evaluation-bleu
description: "Translation quality evaluation with NLTK corpus_bleu/sentence_bleu and smoothing, test-set design and contamination caveats. Use when scoring OPUS-MT directions."
metadata:
  roster-code: C1
  owners: [evaluation-analyst]
  shared-with: [nltk-expert, mt-engineer]
---

# MT evaluation with BLEU (C1)

**Owner (accountable):** `evaluation-analyst`
**Shared with (working competence):** `nltk-expert`, `mt-engineer`

- `corpus_bleu(list_of_references, hypotheses, weights=(0.25,)*4, smoothing_function=None)`; references = list per hypothesis of tokenized reference lists.
- corpus_bleu ≠ mean of sentence_bleu; report corpus BLEU. Use `SmoothingFunction().method1` for sentence-level.
- Tokenize references and hypotheses identically (NLTK `word_tokenize` with the target language).
- ~200 Tatoeba pairs per direction + ~50 hand-written traveler phrases; fixed seed.
- Caveat: OPUS-MT is trained on OPUS data that can include Tatoeba, so BLEU may be optimistic; say so in the report.
- Reference: `knowledge/evaluation-analyst/01-bleu-nltk.md` · https://www.nltk.org/api/nltk.translate.bleu_score.html
