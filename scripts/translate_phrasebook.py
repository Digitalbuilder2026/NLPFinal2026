"""Pre-translate the phrasebook with MarianMT at BUILD time (owner: mt-engineer).

Input : build/phrasebook_base.json  (phrasebook.json shape without `translations`, written by build_nlp.py)
        web/public/data/gazetteer.json (optional: entries are masked during translation)
Output: web/public/data/phrasebook.json  (validated against schemas/phrasebook.schema.json)

Docs: https://huggingface.co/docs/transformers/model_doc/marian (via scripts/mt/marian.py).
Run : .venv/bin/python -m scripts.translate_phrasebook [--force]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

from scripts.common import BUILD_DIR, CACHE_DIR, CONTRACT_VERSION, DATA_OUT, Timer, now_iso, read_json, write_json

TARGETS = ["es", "it", "fr"]
STAMP = CACHE_DIR / "mt" / "phrasebook.stamp"


def _digest(base_path, gaz_path) -> str:
    from scripts.mt import marian

    h = hashlib.sha1()
    h.update(base_path.read_bytes())
    h.update(gaz_path.read_bytes() if gaz_path.exists() else b"no-gazetteer")
    for d in TARGETS:
        h.update(marian.model_label(f"en-{d}").encode())
    return h.hexdigest()


def build(base: dict, entries: list[dict], translate_fn=None) -> dict:
    """Pure part: base dict -> phrasebook dict (no file IO). translate_fn(texts, direction) -> texts."""
    from scripts.mt import marian
    from scripts.mt.masking import translate_with_masking

    translate_fn = translate_fn or marian.translate
    en = [e["en"] for e in base["entries"]]
    per_lang, stats = {}, {}
    for lang in TARGETS:
        res = translate_with_masking(en, f"en-{lang}", entries, translate_fn)
        per_lang[lang] = [r["output"] for r in res]
        stats[lang] = {"masked": sum(1 for r in res if r["n_entities"]), "fallback": sum(r["fallback"] for r in res)}
    out_entries = []
    for i, e in enumerate(base["entries"]):
        item = {k: v for k, v in e.items() if k != "translations"}
        item["translations"] = {lang: per_lang[lang][i] for lang in TARGETS}
        out_entries.append(item)
    return {
        "version": CONTRACT_VERSION,
        "generated_at": now_iso(),
        "models": {f"en-{lang}": marian.model_label(f"en-{lang}") for lang in TARGETS},
        "categories": base["categories"],
        "entries": out_entries,
    }, stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default=str(BUILD_DIR / "phrasebook_base.json"))
    ap.add_argument("--gazetteer", default=str(DATA_OUT / "gazetteer.json"))
    ap.add_argument("--out", default=str(DATA_OUT / "phrasebook.json"))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    from pathlib import Path

    base_p, gaz_p, out_p = Path(a.base), Path(a.gazetteer), Path(a.out)
    with Timer("translate_phrasebook"):
        if not base_p.exists():
            print(f"[translate_phrasebook] missing {base_p}; run scripts.build_nlp first", file=sys.stderr)
            return 2
        digest = _digest(base_p, gaz_p)
        if not a.force and out_p.exists() and STAMP.exists() and STAMP.read_text().strip() == digest:
            print("[translate_phrasebook] inputs and model revisions unchanged; skipping")
            return 0
        base = read_json(base_p)
        entries = read_json(gaz_p).get("entries", []) if gaz_p.exists() else []
        result, stats = build(base, entries)
        write_json(out_p, result, schema="phrasebook")
        STAMP.parent.mkdir(parents=True, exist_ok=True)
        STAMP.write_text(digest + "\n")
        print(f"[translate_phrasebook] {len(result['entries'])} phrases x {len(TARGETS)} languages; "
              f"masking stats {json.dumps(stats)} -> {out_p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
