# BLEU with NLTK (and chrF)

**Sources (official docs, retrieved Dec 2026):**
- https://www.nltk.org/api/nltk.translate.bleu_score.html
- https://www.nltk.org/api/nltk.translate.chrf_score.html
- Papineni et al. (2002); Post (2018) A Call for Clarity in Reporting BLEU Scores

```python
from nltk.translate.bleu_score import corpus_bleu, SmoothingFunction
from nltk.translate.chrf_score import corpus_chrf
refs = [[word_tokenize(r.lower(), language=tgt)] for r in references]
hyps = [word_tokenize(h.lower(), language=tgt) for h in hypotheses]
bleu = corpus_bleu(refs, hyps)                     # weights=(0.25,)*4
chrf = corpus_chrf(references, hypotheses)         # character n-gram F-score, strings
```
- Report corpus BLEU ×100 with 1 decimal, plus n (sentences) and tokenization settings.
- NLTK BLEU is not sacreBLEU; numbers are not directly comparable to model-card scores. Say so.
- **Contamination caveat:** OPUS-MT is trained on OPUS, which can include Tatoeba sentences, so Tatoeba BLEU can be optimistic. Add the hand-written traveler set as an uncontaminated check.
- Store in `eval.json`: `{"bleu":{"en-es":{"score":..,"n":..,"chrf":..}, ...}}`.
