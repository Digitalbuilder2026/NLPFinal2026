"""Tatoeba EN<->ES/IT/FR evaluation pairs -> build/tatoeba_pairs.json (evaluation only).

Owner: data-engineer. Needs HF_TOKEN (dataset is gated "auto": accept the terms once on
https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt). Without a token the script writes
{"skipped": true, ...} and exits 0 (plan decision D6). The token is never printed or written.

Files used (listed via HfApi.list_repo_files): data/test/tatoeba-test.eng-{spa,ita,fra}.tsv
Row format (Tatoeba-Challenge TSV): src_lang, tgt_lang, src_sentence, tgt_sentence (parsed defensively:
the last two columns are the sentences, the first two the language codes when present).

Docs: https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt (license CC BY 2.0 FR),
      https://huggingface.co/docs/huggingface_hub/guides/download
"""
from __future__ import annotations

import argparse
import os
import random
import re
import sys
import unicodedata
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from scripts.common import BUILD_DIR, CONTRACT_VERSION, Timer, env_int, now_iso, write_json  # noqa: E402

DATASET = "Helsinki-NLP/tatoeba_mt"
PAIR_FILES = {"es": "data/test/tatoeba-test.eng-spa.tsv",
              "it": "data/test/tatoeba-test.eng-ita.tsv",
              "fr": "data/test/tatoeba-test.eng-fra.tsv"}
MIN_WORDS, MAX_WORDS = 3, 25
OUT_PATH = BUILD_DIR / "tatoeba_pairs.json"
SOURCE = {"dataset": DATASET, "license": "CC BY 2.0 FR", "url": "https://huggingface.co/datasets/Helsinki-NLP/tatoeba_mt",
          "attribution": "Tatoeba contributors (https://tatoeba.org), via Helsinki-NLP/tatoeba_mt",
          "caveat": "OPUS-MT training data may include Tatoeba sentences: scores can be optimistic."}
_WS = re.compile(r"\s+")


def _norm(s: str) -> str:
    return _WS.sub(" ", unicodedata.normalize("NFC", s)).strip()


def parse_tsv(text: str) -> list[tuple[str, str]]:
    """Return (english, target) per row, handling both 2-column and 4-column layouts and swapped order."""
    rows = []
    for line in text.splitlines():
        cols = line.rstrip("\n").split("\t")
        if len(cols) < 2:
            continue
        a, b = _norm(cols[-2]), _norm(cols[-1])
        if len(cols) >= 4 and cols[0].strip().lower() != "eng" and cols[1].strip().lower() == "eng":
            a, b = b, a  # file stores target first
        if a and b:
            rows.append((a, b))
    return rows


def select_pairs(rows: list[tuple[str, str]], lang: str, n: int, seed: int) -> list[dict]:
    """Filter 3-25 words on both sides, dedupe on the English side, seeded sample of n (sorted by source order)."""
    seen: set[str] = set()
    cand = []
    for idx, (en, tgt) in enumerate(rows):
        if not (MIN_WORDS <= len(en.split()) <= MAX_WORDS and MIN_WORDS <= len(tgt.split()) <= MAX_WORDS):
            continue
        key = en.lower()
        if key in seen:
            continue
        seen.add(key)
        cand.append((idx, en, tgt))
    rng = random.Random(f"{seed}-{lang}")
    chosen = sorted(rng.sample(cand, min(n, len(cand))))
    return [{"id": f"{lang}-{idx:05d}", "en": en, "tgt": tgt} for idx, en, tgt in chosen]


def run(max_pairs: int, seed: int) -> int:
    with Timer("fetch_tatoeba"):
        token = os.environ.get("HF_TOKEN", "").strip()
        base = {"version": CONTRACT_VERSION, "generated_at": now_iso(), "source": SOURCE}
        if not token:
            write_json(OUT_PATH, {**base, "skipped": True, "reason": "HF_TOKEN not set", "pairs": {}})
            print("[fetch_tatoeba] HF_TOKEN not set -> skipped (BLEU will use the hand-written traveler pairs)")
            return 0
        from huggingface_hub import hf_hub_download

        pairs: dict[str, list[dict]] = {}
        try:
            for lang, fname in PAIR_FILES.items():
                path = hf_hub_download(repo_id=DATASET, repo_type="dataset", filename=fname, token=token)
                rows = parse_tsv(Path(path).read_text(encoding="utf-8"))
                pairs[lang] = select_pairs(rows, lang, max_pairs, seed)
                print(f"[fetch_tatoeba] {lang}: {len(rows)} rows -> {len(pairs[lang])} pairs")
        except Exception as exc:  # gated/not accepted, network...; degrade, do not fail the build
            reason = f"download failed: {type(exc).__name__}"  # message may echo URLs; keep it generic
            print(f"[fetch_tatoeba] {reason}; skipping", file=sys.stderr)
            write_json(OUT_PATH, {**base, "skipped": True, "reason": reason, "pairs": {}})
            return 0
        write_json(OUT_PATH, {**base, "skipped": False, "reason": None,
                              "source": {**SOURCE, "seed": seed, "max_pairs": max_pairs, "files": PAIR_FILES},
                              "pairs": pairs})
        return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-pairs", type=int, default=env_int("EVAL_MAX_PAIRS", 200))
    ap.add_argument("--seed", type=int, default=env_int("SEED", 2026))
    a = ap.parse_args(argv)
    return run(a.max_pairs, a.seed)


if __name__ == "__main__":
    raise SystemExit(main())
