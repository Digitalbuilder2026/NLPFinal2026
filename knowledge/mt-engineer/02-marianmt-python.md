# MarianMT in Python (build-time phrasebook)

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/docs/transformers/model_doc/marian

```python
from transformers import MarianMTModel, MarianTokenizer
name = "Helsinki-NLP/opus-mt-en-es"
tok = MarianTokenizer.from_pretrained(name); model = MarianMTModel.from_pretrained(name)
batch = tok(["Where is the train station?"], return_tensors="pt", padding=True, truncation=True)
out = model.generate(**batch, num_beams=4, max_new_tokens=128)
tok.batch_decode(out, skip_special_tokens=True)
```
- Docs notes: each model is ~298 MB on disk (fp32 PyTorch); models were trained with Marian C++ and converted. Max sequence length is 512 tokens. Multilingual models (e.g. `opus-mt-en-ROMANCE`) need a target token like `>>fr<<`; our bilingual models do not.
- Use `torch.no_grad()` and CPU-only torch. Batch 16–32 phrases. Set `torch.manual_seed` for determinism; beam search is deterministic anyway.
- Output goes into `phrasebook.json` → `translations.{es,it,fr}` (EN source) and back-translations for QA.
