"""Fetch the six browser translation models (Xenova/opus-mt-*, quantized ONNX) at BUILD time only.

Owner: mt-engineer. Output: web/public/models/Xenova/opus-mt-<dir>/ (git-ignored, served at /models/).

Docs: https://huggingface.co/docs/huggingface_hub/guides/download (snapshot_download, allow_patterns,
revision). Layout expected by Transformers.js v4 with dtype "q8":
https://huggingface.co/docs/transformers.js/guides/dtypes  (onnx/<name>_quantized.onnx).

Run: .venv/bin/python -m scripts.fetch_models [--force] [--only en-es,es-en]
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

import os

# Xet download hosts are blocked behind some proxies; plain HTTPS works everywhere (harmless on Netlify).
# Must be set before huggingface_hub is imported.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from scripts.common import DIRECTIONS, ROOT, Timer
from scripts.mt.marian import BROWSER_IDS, BROWSER_REVISIONS

MODELS_OUT = ROOT / "web" / "public" / "models"
ALLOW = [
    "config.json",
    "generation_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "onnx/encoder_model_quantized.onnx",
    "onnx/decoder_model_merged_quantized.onnx",
]
BIG = 50 * 1024 * 1024  # Netlify size check: log every file above 50 MB


def fetch_one(direction: str, force: bool = False) -> list[tuple[str, int]]:
    """Return [(relative_path, size)] of the files now present in the output dir."""
    from huggingface_hub import snapshot_download

    repo = BROWSER_IDS[direction]
    dest = MODELS_OUT / repo
    files = []
    stamp = dest / ".revision"
    current = (not force and stamp.exists() and stamp.read_text().strip() == BROWSER_REVISIONS[direction]
               and all((dest / p).exists() for p in ALLOW))
    if current:  # nothing to do, no network round trip
        return [(p, (dest / p).stat().st_size) for p in ALLOW]
    snap = snapshot_download(repo, revision=BROWSER_REVISIONS[direction], allow_patterns=ALLOW)
    for rel in ALLOW:
        src = Path(snap) / rel
        if not src.exists():
            raise FileNotFoundError(f"{repo}@{BROWSER_REVISIONS[direction]} has no {rel}")
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if force or not out.exists() or out.stat().st_size != src.stat().st_size:
            shutil.copyfile(src.resolve(), out)
        files.append((rel, out.stat().st_size))
    (dest / ".revision").write_text(BROWSER_REVISIONS[direction] + "\n")
    return files


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="re-copy even if files look current")
    ap.add_argument("--only", default="", help="comma-separated directions, default all six")
    args = ap.parse_args(argv)
    dirs = [d for d in args.only.split(",") if d] or DIRECTIONS
    bad = [d for d in dirs if d not in DIRECTIONS]
    if bad:
        ap.error(f"unknown directions {bad}")
    total = 0
    with Timer("fetch_models"):
        for d in dirs:
            t0 = time.perf_counter()
            files = fetch_one(d, args.force)
            size = sum(s for _, s in files)
            total += size
            print(f"[fetch_models] {BROWSER_IDS[d]}@{BROWSER_REVISIONS[d][:8]}  {size / 1e6:6.1f} MB  "
                  f"({time.perf_counter() - t0:.1f}s)", flush=True)
            for rel, s in files:
                if s > BIG:
                    print(f"[fetch_models]   LARGE FILE >50MB: {rel} {s / 1e6:.1f} MB", flush=True)
        print(f"[fetch_models] total {total / 1e6:.1f} MB in {len(dirs)} model dirs -> {MODELS_OUT}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
