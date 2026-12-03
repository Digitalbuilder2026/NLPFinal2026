# OPUS-MT models for the six directions

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/Helsinki-NLP/opus-mt-en-es
- https://huggingface.co/Xenova/opus-mt-en-es
- https://github.com/Helsinki-NLP/Opus-MT
- Tiedemann & Thottingal (2020), OPUS-MT — Building open translation services for the World, EAMT

| Direction | PyTorch (build) | ONNX (browser) |
|---|---|---|
| EN→ES | `Helsinki-NLP/opus-mt-en-es` | `Xenova/opus-mt-en-es` |
| ES→EN | `Helsinki-NLP/opus-mt-es-en` | `Xenova/opus-mt-es-en` |
| EN→IT | `Helsinki-NLP/opus-mt-en-it` | `Xenova/opus-mt-en-it` |
| IT→EN | `Helsinki-NLP/opus-mt-it-en` | `Xenova/opus-mt-it-en` |
| EN→FR | `Helsinki-NLP/opus-mt-en-fr` | `Xenova/opus-mt-en-fr` |
| FR→EN | `Helsinki-NLP/opus-mt-fr-en` | `Xenova/opus-mt-fr-en` |
- Marian transformer models (~75M params) trained on OPUS data with SentencePiece vocabularies. Each card lists Tatoeba/newstest BLEU scores.
- Xenova repos hold `config.json`, `generation_config.json`, `tokenizer.json`, `tokenizer_config.json` and `onnx/encoder_model*.onnx`, `onnx/decoder_model_merged*.onnx` in several precisions (fp32, quantized/int8, fp16 ...). Ship **only** the precision we load (usually quantized) to stay within Netlify size limits.
- Check the file list with the Hugging Face Hub before downloading; pin `revision`.
