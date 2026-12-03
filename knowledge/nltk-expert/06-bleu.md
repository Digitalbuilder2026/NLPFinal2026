# BLEU in NLTK

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/api/nltk.translate.bleu_score.html
- Papineni et al. (2002) BLEU; Chen & Cherry (2014) smoothing methods

```python
from nltk.translate.bleu_score import corpus_bleu, sentence_bleu, SmoothingFunction
corpus_bleu(list_of_references, hypotheses, weights=(0.25,0.25,0.25,0.25),
            smoothing_function=None, auto_reweigh=False)
sentence_bleu(references, hypothesis, weights=(0.25,)*4, smoothing_function=None, auto_reweigh=False)
chencherry = SmoothingFunction(); chencherry.method1  # methods 0..7
```
- Inputs are **token lists**. `list_of_references[i]` is a list of reference token lists for `hypotheses[i]`.
- `corpus_bleu` pools n-gram counts over the whole corpus (it is **not** the average of `sentence_bleu`). Report corpus BLEU.
- Short sentences often have zero 4-gram matches → BLEU 0 without smoothing. Use `method1` for sentence-level scores.
- Tokenize references and hypotheses the same way (`word_tokenize(..., language=target)`), lowercase consistently, and report the settings.
- Owned by `evaluation-analyst`; NLTK expert reviews the tokenization.
