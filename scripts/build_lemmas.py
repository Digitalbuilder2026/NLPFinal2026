"""Build web/public/data/lemmas_{en,es,it,fr}.json (owner: spacy-expert).

Sources per language (priority order = attribution order in ``stats.sources``):
  phrasebook        EN: phrasebook entries' ``en``;  ES/IT/FR: ``translations[lang]``
  eval_pairs        scripts/eval/traveler_pairs.json (optional; any list/dict shape with lang-keyed strings)
  tatoeba           build/tatoeba_pairs.json targets (optional; skipped when {"skipped": true})
  corpus_top_vocab  EN only: the 3000 most frequent surface forms over a seeded subset of build/sample.json
                    (spaCy run directly over the review text, tagger + lemmatizer only)

Each entry is attributed to the first source that produced it, so the stats sum to ``n_entries``.
Run: .venv/bin/python -m scripts.build_lemmas [--force] [--out DIR]
spaCy docs: https://spacy.io/usage/linguistic-features#lemmatization , https://spacy.io/api/language#pipe
"""
from __future__ import annotations

import argparse
import hashlib
import json
from importlib import metadata as md
import random
import sys
from collections import Counter
from pathlib import Path

from scripts import common
from scripts.common import BUILD_DIR, DATA_OUT, LANGS, ROOT, Timer, now_iso, read_json, write_json
from scripts.nlp import spacy_part

TOP_VOCAB = 3000
CORPUS_SUBSET = 3000          # reviews analysed for the corpus vocabulary
MAX_ENTRIES = 20000           # schema maxProperties


def _walk_strings(obj, lang: str):
    """Yield strings found under key == lang (case-insensitive) in an arbitrary list/dict structure."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and k.lower() == lang and isinstance(v, str):
                yield v
            else:
                yield from _walk_strings(v, lang)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_strings(v, lang)


def gather_texts(lang: str, data_dir: Path, build_dir: Path, pairs_path: Path) -> dict[str, list[str]]:
    texts: dict[str, list[str]] = {}
    pb = data_dir / "phrasebook.json"
    if pb.exists():
        entries = read_json(pb)["entries"]
        texts["phrasebook"] = [e["en"] for e in entries] if lang == "en" else \
            [e["translations"][lang] for e in entries]
    else:
        print(f"[build_lemmas] warning: {pb} missing; phrasebook source skipped", file=sys.stderr)
    if pairs_path.exists():
        texts["eval_pairs"] = list(_walk_strings(read_json(pairs_path), lang))
    tat = build_dir / "tatoeba_pairs.json"
    if tat.exists():
        t = read_json(tat)
        if not t.get("skipped"):
            if lang == "en":
                texts["tatoeba"] = [p["en"] for ls in t["pairs"].values() for p in ls]
            else:
                texts["tatoeba"] = [p["tgt"] for p in t["pairs"].get(lang, [])]
    return texts


def corpus_vocab_analyses(nlp, sample_path: Path, seed: int):
    """Top-N surface forms (with analyses) from a seeded subset of the review sample (EN)."""
    sample = read_json(sample_path)
    reviews = sample["reviews"]
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(len(reviews)), min(CORPUS_SUBSET, len(reviews))))
    texts = [t for i in idx for t in (reviews[i]["positive_text"], reviews[i]["negative_text"]) if t]
    with nlp.select_pipes(disable=["parser", "ner"]):
        acc = spacy_part.collect_analyses(nlp, texts, batch_size=256)
    top = sorted(acc, key=lambda s: -sum(acc[s].values()))[:TOP_VOCAB]
    return {s: acc[s] for s in top}


def build_language(lang: str, data_dir: Path, build_dir: Path, pairs_path: Path, seed: int) -> dict:
    nlp = spacy_part.load(lang, with_ruler=False)
    entries: dict[str, dict] = {}
    sources: dict[str, int] = {}
    texts = gather_texts(lang, data_dir, build_dir, pairs_path)
    for name in ("phrasebook", "eval_pairs", "tatoeba"):
        if name not in texts:
            continue
        with nlp.select_pipes(disable=["parser", "ner"]):
            lex = {s: spacy_part.best_analysis(c)
                   for s, c in spacy_part.collect_analyses(nlp, texts[name]).items()}
        new = {s: v for s, v in lex.items() if s not in entries}
        entries.update(new)
        sources[name] = len(new)
    sample_path = build_dir / "sample.json"
    if lang == "en" and sample_path.exists():
        top = corpus_vocab_analyses(nlp, sample_path, seed)
        new = {s: spacy_part.best_analysis(c) for s, c in top.items() if s not in entries}
        entries.update(new)
        sources["corpus_top_vocab"] = len(new)
    if len(entries) > MAX_ENTRIES:
        entries = dict(list(entries.items())[:MAX_ENTRIES])
    return {
        "version": common.CONTRACT_VERSION,
        "generated_at": now_iso(),
        "lang": lang,
        "model": spacy_part.model_id(nlp),
        "stats": {"n_entries": len(entries), "sources": sources},
        "entries": dict(sorted(entries.items())),
    }


STAMP_CODE = ["scripts/build_lemmas.py", "scripts/nlp/spacy_part.py", "scripts/common.py",
              "schemas/lemmas.schema.json"]


def _content_bytes(p: Path) -> bytes:
    """File bytes; for JSON objects drop the volatile top-level ``generated_at`` (phrasebook is rewritten each build)."""
    raw = p.read_bytes()
    if p.suffix == ".json":
        try:
            obj = json.loads(raw)
        except ValueError:
            return raw
        if isinstance(obj, dict):
            obj.pop("generated_at", None)
            return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    return raw


def _input_stamp(lang: str, data_dir: Path, build_dir: Path, pairs_path: Path, seed: int) -> str:
    """sha256 over code, input *content* (not mtimes), seed and spaCy/model versions (plan section 2 rule 10)."""
    h = hashlib.sha256(f"{lang}|{seed}|{spacy_part.MODELS[lang]}|{TOP_VOCAB}|{CORPUS_SUBSET}".encode())
    for rel in STAMP_CODE:
        p = ROOT / rel
        h.update(p.read_bytes() if p.exists() else b"-")
    for pkg in ("spacy", spacy_part.MODELS[lang]):
        try:
            h.update(f"{pkg}=={md.version(pkg)}".encode())
        except md.PackageNotFoundError:
            h.update(f"{pkg}==?".encode())
    for p in (data_dir / "phrasebook.json", pairs_path, build_dir / "tatoeba_pairs.json"):
        h.update(_content_bytes(p) if p.exists() else b"-")
    if lang == "en":   # only EN reads the review sample
        sp = build_dir / "sample.json"
        h.update(sp.read_bytes() if sp.exists() else b"-")
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", type=Path, default=DATA_OUT, help="output dir (default web/public/data)")
    ap.add_argument("--build-dir", type=Path, default=BUILD_DIR)
    ap.add_argument("--pairs", type=Path, default=ROOT / "scripts/eval/traveler_pairs.json")
    ap.add_argument("--langs", nargs="*", default=LANGS)
    args = ap.parse_args(argv)
    seed = common.env_int("SEED", 2026)
    with Timer("build_lemmas"):
        for lang in args.langs:
            out = args.out / f"lemmas_{lang}.json"
            stamp_file = args.build_dir / f".lemmas_{lang}.stamp"
            stamp = _input_stamp(lang, args.out, args.build_dir, args.pairs, seed)
            if (not args.force and out.exists() and stamp_file.exists()
                    and stamp_file.read_text() == stamp):
                print(f"[build_lemmas] {lang}: up to date, skipped")
                continue
            doc = build_language(lang, args.out, args.build_dir, args.pairs, seed)
            write_json(out, doc, schema="lemmas")
            args.build_dir.mkdir(parents=True, exist_ok=True)
            stamp_file.write_text(stamp)
            print(f"[build_lemmas] {lang}: {doc['stats']['n_entries']} entries {doc['stats']['sources']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
