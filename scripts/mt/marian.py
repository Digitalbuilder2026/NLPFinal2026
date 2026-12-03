"""Build-time MarianMT (OPUS-MT) translation, CPU only (owner: mt-engineer).

Docs relied on:
- MarianMTModel / MarianTokenizer: https://huggingface.co/docs/transformers/model_doc/marian
- snapshot_download (allow_patterns, revision): https://huggingface.co/docs/huggingface_hub/guides/download
- HfApi.model_info(...).sha: https://huggingface.co/docs/huggingface_hub/package_reference/hf_api

Generation settings (documented mismatch notes)
-----------------------------------------------
* Python build: beam search, ``num_beams=4`` (= the value in each repo's generation_config.json),
  ``max_new_tokens=256``, deterministic (no sampling).
* Browser (Transformers.js, web/src/translator.js): same generation_config.json is shipped, we pass
  ``num_beams=4`` explicitly, ``max_new_tokens=256``. The browser runs the *int8-quantized* Xenova
  ONNX export, the build runs the fp32 PyTorch Helsinki-NLP weights, so outputs can differ slightly
  (quantization noise). That difference is expected and should be mentioned in the report.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

import os

# Xet download hosts are blocked behind some proxies; plain HTTPS works everywhere (harmless on Netlify).
# Must be set before huggingface_hub is imported.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from scripts.common import CACHE_DIR, DIRECTIONS  # noqa: F401  (importing sets HF_HOME default)

MODEL_IDS = {d: f"Helsinki-NLP/opus-mt-{d}" for d in DIRECTIONS}
BROWSER_IDS = {d: f"Xenova/opus-mt-{d}" for d in DIRECTIONS}

# Pinned commit shas resolved with HfApi().model_info(repo).sha on 2026-12-03.
REVISIONS = {
    "en-es": "5bc4493d463cf000c1f0b50f8d56886a392ed4ab",
    "es-en": "c96e2c5399ebfae4fc43d9669556b9afa74bb69d",
    "en-it": "be5a254d936f1a8c8da080406ca582a6615e6658",
    "it-en": "42556a0848fc726f4d27399f20b19ff6f01afe11",
    "en-fr": "dd7f6540a7a48a7f4db59e5c0b9c42c8eea67f18",
    "fr-en": "c4aed37b318c763fd177aa449b44e3b783cc6c02",
}
BROWSER_REVISIONS = {
    "en-es": "4b002a4c7edd54a7ced58877258b87f7efd3f892",
    "es-en": "eadfd7c658a9d8929ac3b8e996b68a68e2c7d480",
    "en-it": "075406e3c8c2c30634d4a1bd8f00c21d9e162011",
    "it-en": "fd0b89b9c052adc1f2f64152f555aa17353728be",
    "en-fr": "28726206f80896b90035bd99cccd5cc1e151f916",
    "fr-en": "6b166a182780e118c997879d0ad5be4b53671644",
}

# Only one weight format per repo (fr-en is the only one with safetensors on the Hub).
WEIGHTS = {d: "pytorch_model.bin" for d in DIRECTIONS}
WEIGHTS["fr-en"] = "model.safetensors"
_TOKENIZER_FILES = ["config.json", "generation_config.json", "tokenizer_config.json",
                    "vocab.json", "source.spm", "target.spm"]

NUM_BEAMS = 4
MAX_NEW_TOKENS = 256
CACHE_FILE = CACHE_DIR / "mt" / "translations.json"

_models: dict[str, tuple] = {}
_cache: dict[str, str] | None = None
_lock = threading.Lock()


def model_label(direction: str) -> str:
    """'Helsinki-NLP/opus-mt-en-es@<sha>' (goes into phrasebook.json / eval.json)."""
    return f"{MODEL_IDS[direction]}@{REVISIONS[direction]}"


def _cache_key(direction: str, text: str) -> str:
    return hashlib.sha1(f"{direction}|{REVISIONS[direction]}|{text}".encode("utf-8")).hexdigest()


def _load_cache() -> dict[str, str]:
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cache = {}
    return _cache


def _save_cache() -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(_load_cache(), ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, CACHE_FILE)


def download(direction: str) -> str:
    """Download the pinned PyTorch repo into HF_HOME; return the local snapshot dir."""
    from huggingface_hub import snapshot_download

    return snapshot_download(
        MODEL_IDS[direction],
        revision=REVISIONS[direction],
        allow_patterns=[*_TOKENIZER_FILES, WEIGHTS[direction]],
    )


def _load(direction: str):
    if direction in _models:
        return _models[direction]
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    path = download(direction)
    tok = MarianTokenizer.from_pretrained(path)
    model = MarianMTModel.from_pretrained(path).eval()
    torch.set_num_threads(max(1, (os.cpu_count() or 2)))
    _models[direction] = (tok, model)
    return _models[direction]


def translate(texts: list[str], direction: str, batch_size: int = 16) -> list[str]:
    """Translate a list of sentences. Deterministic (beam search), cached on disk."""
    if direction not in MODEL_IDS:
        raise ValueError(f"unknown direction {direction!r}; expected one of {sorted(MODEL_IDS)}")
    with _lock:
        cache = _load_cache()
        todo = []
        for t in dict.fromkeys(texts):  # unique, order kept
            if _cache_key(direction, t) not in cache and t.strip():
                todo.append(t)
        if todo:
            import torch

            tok, model = _load(direction)
            # Sort by length so padding is small; results are re-keyed by text so order is irrelevant.
            todo.sort(key=len)
            for i in range(0, len(todo), batch_size):
                chunk = todo[i:i + batch_size]
                batch = tok(chunk, return_tensors="pt", padding=True, truncation=True, max_length=512)
                with torch.inference_mode():
                    out = model.generate(**batch, num_beams=NUM_BEAMS, max_new_tokens=MAX_NEW_TOKENS,
                                         do_sample=False)
                for src, hyp in zip(chunk, tok.batch_decode(out, skip_special_tokens=True)):
                    cache[_cache_key(direction, src)] = hyp
            _save_cache()
        return [cache.get(_cache_key(direction, t), "") for t in texts]


if __name__ == "__main__":  # smoke test: python -m scripts.mt.marian
    for d, s in [("en-es", "Where is the train station?"), ("fr-en", "Où est la gare ?")]:
        print(d, translate([s], d))
