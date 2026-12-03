# 06 — Translation Engine (the part NLTK/spaCy don't do)

## Recommended models: Helsinki-NLP OPUS-MT (MarianMT)

One small bilingual model per direction. All are **Apache-2.0**, about **75M parameters**, and all were verified on the Hugging Face Hub as **live on the `hf-inference` Inference Provider** (Dec 2026).

| Direction | Hub model | ONNX for browser (Transformers.js) |
|---|---|---|
| EN → ES | `Helsinki-NLP/opus-mt-en-es` | `Xenova/opus-mt-en-es` |
| ES → EN | `Helsinki-NLP/opus-mt-es-en` | `Xenova/opus-mt-es-en` |
| EN → IT | `Helsinki-NLP/opus-mt-en-it` | `Xenova/opus-mt-en-it` |
| IT → EN | `Helsinki-NLP/opus-mt-it-en` | `Xenova/opus-mt-it-en` |
| EN → FR | `Helsinki-NLP/opus-mt-en-fr` | `Xenova/opus-mt-en-fr` |
| FR → EN | `Helsinki-NLP/opus-mt-fr-en` | `Xenova/opus-mt-fr-en` |

Notes:
- `Helsinki-NLP/opus-mt-en-ROMANCE` / `ROMANCE-en` are single multilingual alternatives (EN→ROMANCE needs a target token like `>>es<<`). They mean fewer models but slightly lower quality. Per-pair models are preferred.
- Larger alternatives if quality matters more than cost: `facebook/nllb-200-distilled-600M` (CC BY-NC, non-commercial), `facebook/m2m100_418M` (MIT), or an LLM via HF Inference Providers. Keep these as stretch options.

## Three ways to run them (in fallback order)
1. **HF Inference Providers** (`hf-inference`), called from a Netlify Function with the team's HF token. No infrastructure to manage. HF Pro includes monthly inference credits (check the current amount on the HF billing page).
2. **Inside our HF Space** with `transformers` + `sentencepiece` on CPU. Load all 6 models at startup (~300 MB each in fp32 on disk; consider loading lazily per pair).
3. **In the browser** with Transformers.js (`pipeline("translation", "Xenova/opus-mt-en-es")`). Works offline and is the basis for the Android build.

## Quality evaluation (for the report)
- Use NLTK `corpus_bleu` (and optionally `sacrebleu`/chrF) on Tatoeba or FLORES pairs, ~200 sentences per direction. See [04-dataset.md](04-dataset.md#translation-evaluation-set-needed-for-bleu).
- Compare "plain MT" vs "MT + spaCy entity protection" on sentences containing named entities. This is an ablation that shows spaCy's value.
- Hand-check ~30 traveler phrases per language (politeness, formal *usted/Lei/vous*).
