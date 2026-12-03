"""Composer: NLTK + spaCy over the review sample -> insights, gazetteer, phrasebook base, SVGs (owner: data-engineer).

Reads  build/sample.json (schema "sample").
Writes web/public/data/insights.json, web/public/data/gazetteer.json, web/public/data/svg/pNNN.svg,
       build/phrasebook_base.json (phrasebook entries without translations; translate_phrasebook adds them).
Aggregates only: no raw review text leaves build/.

Run: .venv/bin/python -m scripts.build_nlp [--force]
Docs relied on: json.dump/hashlib (stdlib); nltk.__version__ (https://www.nltk.org/);
spaCy Language.pipe (https://spacy.io/api/language#pipe) and displaCy (https://spacy.io/usage/visualizers)
are called through scripts/nlp/spacy_part.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from scripts import common
from scripts.common import BUILD_DIR, CACHE_DIR, DATA_OUT, ROOT, Timer, now_iso, read_json, write_json, validate

CATEGORY_ORDER = ["basics", "hotel", "food", "transport", "directions", "problems"]
MAX_ENTRIES = 120
MAX_NER_PER_CITY = 3
# Template per entity label (D5): only the first two LANDMARK/TRANSPORT per city, <= 3 per city overall.
TEMPLATES = {
    "LANDMARK": ["How do I get to {X}?", "Is {X} far from here?"],
    "TRANSPORT": ["Which metro line goes to {X}?", "How do I get to {X}?"],
}
STAMP_INPUTS = ["scripts/nlp/nltk_part.py", "scripts/nlp/spacy_part.py", "scripts/nlp/entity_patterns.json",
                "scripts/data/phrases_seed.json", "scripts/build_nlp.py"]


# --------------------------------------------------------------------------- pure helpers

def group_by_city(reviews: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for r in reviews:
        out[r["city"]].append(r)
    return dict(out)


def confirm_seed(keywords: list[str], colls: list[dict]) -> dict | None:
    """Best mined collocation confirming a seed: keyword == term (preferred), or one contains the other.
    Returns the mined item or None."""
    best, best_key = None, None
    for kw in keywords:
        kw = kw.lower().strip()
        for c in colls:
            t = c["term"].lower()
            if kw == t:
                rank = 2
            elif kw in t or t in kw:
                rank = 1
            else:
                continue
            key = (rank, c["count"])
            if best_key is None or key > best_key:
                best, best_key = c, key
    return best


def seed_entries(seeds: list[dict], colls: list[dict]) -> list[dict]:
    out = []
    for s in seeds:
        hit = confirm_seed(s.get("keywords", []), colls)
        e = {"category": s["category"], "en": s["en"]}
        if hit:
            e["source"] = f"collocation:{hit['term']}"
            e["evidence"] = {"term": hit["term"], "count": int(hit["count"]), "city": None}
        else:
            e["source"] = "curated"
        out.append(e)
    return out


def ner_entries(insights_cities: dict, existing: list[dict], mask_lookup: dict[str, bool]) -> list[dict]:
    """<= 3 templated phrases per city from the top LANDMARK / TRANSPORT entities (spaCy EntityRuler hits)."""
    texts = " || ".join(e["en"].lower() for e in existing)
    used: set[str] = set()
    out = []
    for city in common.CITIES:
        blk = (insights_cities.get(city) or {}).get("spacy") or {}
        cands = [("LANDMARK", e) for e in blk.get("landmarks", [])] + \
                [("TRANSPORT", e) for e in blk.get("transport", [])]
        # order: landmarks first (already by count), then transport; take at most 2 landmarks + 1 transport
        picked, n_lm = [], 0
        for label, e in cands:
            if len(picked) >= MAX_NER_PER_CITY:
                break
            name = e["text"]
            if name.lower() in texts or name.lower() in used or e["count"] <= 0:
                continue
            if not mask_lookup.get(name.lower(), True):      # skip generic words ("Metro")
                continue
            if label == "LANDMARK":
                if n_lm >= 2:
                    continue
                n_lm += 1
            picked.append((label, e))
        for i, (label, e) in enumerate(picked):
            tpl = TEMPLATES[label][0 if label == "TRANSPORT" or i == 0 else 1]
            phrase = tpl.format(X=e["text"])
            used.add(e["text"].lower())
            out.append({"category": "directions", "en": phrase, "source": f"ner:{e['text']}",
                        "evidence": {"term": e["text"], "count": int(e["count"]), "city": city}})
    return out


def assemble_base(entries: list[dict], nlp, svg_dir: Path | None, spacy_part) -> list[dict]:
    """Assign ids, add lemmas/noun chunks, write SVGs (when svg_dir given)."""
    final = []
    if svg_dir is not None:
        svg_dir.mkdir(parents=True, exist_ok=True)
        for old in svg_dir.glob("p[0-9][0-9][0-9].svg"):
            old.unlink()
    for i, e in enumerate(entries[:MAX_ENTRIES], start=1):
        pid = f"p{i:03d}"
        info = spacy_part.phrase_info(nlp, e["en"])
        item = {"id": pid, "category": e["category"], "en": e["en"],
                "lemmas": info["lemmas"] or [e["en"].lower()], "noun_chunks": info["noun_chunks"],
                "svg": f"svg/{pid}.svg", "source": e["source"]}
        if "evidence" in e:
            item["evidence"] = e["evidence"]
        if svg_dir is not None:
            (svg_dir / f"{pid}.svg").write_text(spacy_part.dep_svg(nlp, e["en"]), encoding="utf-8")
        final.append(item)
    return final


def validate_base(base: dict) -> None:
    """Add dummy models/translations in memory and validate against the phrasebook schema."""
    probe = json.loads(json.dumps(base))
    probe["models"] = {"en-es": "x", "en-it": "x", "en-fr": "x"}
    for e in probe["entries"]:
        e["translations"] = {"es": "x", "it": "x", "fr": "x"}
    validate(probe, "phrasebook")


# --------------------------------------------------------------------------- stamp

def _stamp(sample_path: Path, seeds_path: Path) -> str:
    h = hashlib.sha256()
    for rel in STAMP_INPUTS:
        p = ROOT / rel
        h.update(p.read_bytes() if p.exists() else b"-")
    h.update(sample_path.read_bytes())
    h.update(seeds_path.read_bytes())
    return h.hexdigest()


# --------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sample", type=Path, default=BUILD_DIR / "sample.json")
    ap.add_argument("--seeds", type=Path, default=ROOT / "scripts/data/phrases_seed.json")
    ap.add_argument("--out", type=Path, default=DATA_OUT, help="data output dir (insights, gazetteer, svg/)")
    ap.add_argument("--build-dir", type=Path, default=BUILD_DIR)
    ap.add_argument("--stamp", type=Path, default=CACHE_DIR / "build_nlp.stamp")
    args = ap.parse_args(argv)

    outs = [args.out / "insights.json", args.out / "gazetteer.json", args.build_dir / "phrasebook_base.json"]
    stamp = _stamp(args.sample, args.seeds)
    if not args.force and args.stamp.exists() and args.stamp.read_text().strip() == stamp \
            and all(p.exists() for p in outs):
        print("[build_nlp] up to date (stamp match); use --force to rerun")
        return 0

    common.ensure_nltk_path()
    import nltk
    from scripts.nlp import nltk_part, spacy_part

    t_all = Timer("build_nlp").__enter__()
    with Timer("load_sample"):
        sample = read_json(args.sample)
        validate(sample, "sample")
        reviews = sample["reviews"]
        by_city = group_by_city(reviews)

    with Timer("nltk_blocks"):
        city_blocks: dict[str, dict] = {}
        for city in common.CITIES:
            rs = by_city.get(city, [])
            scores = [r["reviewer_score"] for r in rs]
            city_blocks[city] = {
                "n_reviews": len(rs),
                "avg_reviewer_score": round(statistics.fmean(scores), 2) if scores else 0.0,
                "nltk": nltk_part.city_nltk_block(rs),
                "vader": nltk_part.city_vader_block(rs),
            }

    with Timer("spacy_analyze"):
        nlp = spacy_part.load("en")
        res = spacy_part.analyze_corpus(nlp, reviews, sentiment_fn=lambda t: nltk_part.vader(t)["compound"])
        for city in common.CITIES:
            city_blocks[city]["spacy"] = res["cities"].get(city) or {
                "entities": [], "brands": [], "landmarks": [], "transport": [], "aspects": [], "aspect_pairs": []}

    src = sample["source"]
    insights = {
        "version": common.CONTRACT_VERSION, "generated_at": now_iso(),
        "corpus": {"dataset": src["dataset"], "revision": src["revision"], "seed": sample["params"]["seed"],
                   "per_city": sample["params"]["per_city"], "n_reviews": len(reviews)},
        "models": {"nltk": nltk.__version__, "spacy": spacy_part.model_id(nlp),
                   "vader_thresholds": {"pos": nltk_part.VADER_POS, "neg": nltk_part.VADER_NEG}},
        "cities": city_blocks,
    }
    write_json(args.out / "insights.json", insights, schema="insights")

    with Timer("gazetteer"):
        entries = spacy_part.build_gazetteer_entries(res["entity_counts"], reviews)
        gaz = {
            "version": common.CONTRACT_VERSION, "generated_at": now_iso(),
            "placeholder_format": "XENT{n}X", "models": {"en": spacy_part.model_id(nlp)},
            "stats": {"n_entries": len(entries),
                      "by_label": dict(sorted(Counter(e["label"] for e in entries).items())),
                      "by_source": dict(sorted(Counter(e["source"] for e in entries).items()))},
            "entries": entries,
        }
        write_json(args.out / "gazetteer.json", gaz, schema="gazetteer")

    with Timer("phrasebook_base"):
        colls = nltk_part.mine_collocations(reviews)
        seeds = read_json(args.seeds)["phrases"]
        mask_lookup = {p["pattern"].lower(): bool(p.get("mask", True))
                       for p in spacy_part.load_patterns() if isinstance(p["pattern"], str)}
        ents = seed_entries(seeds, colls)
        ents += ner_entries(city_blocks, ents, mask_lookup)
        ents = ents[:MAX_ENTRIES]
        final = assemble_base(ents, nlp, args.out / "svg", spacy_part)
        present = {e["category"] for e in final}
        base = {"version": common.CONTRACT_VERSION, "generated_at": now_iso(),
                "categories": [c for c in CATEGORY_ORDER if c in present], "entries": final}
        validate_base(base)
        write_json(args.build_dir / "phrasebook_base.json", base)

    args.stamp.parent.mkdir(parents=True, exist_ok=True)
    args.stamp.write_text(stamp)
    t_all.__exit__(None, None, None)
    by_src = Counter(e["source"].split(":")[0] for e in final)
    print(f"[build_nlp] phrasebook entries by source: {dict(by_src)}; gazetteer by label: {gaz['stats']['by_label']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
