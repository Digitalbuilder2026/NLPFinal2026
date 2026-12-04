"""Evaluation experiments E1-E4 -> web/public/data/eval.json (owner: evaluation-analyst).

E1  BLEU + chrF per direction (NLTK corpus_bleu / corpus_chrf via scripts.nlp.nltk_part).
    Test set = Tatoeba (build/tatoeba_pairs.json) when it was fetched (needs HF_TOKEN), with the
    hand-written traveler pairs reported alongside; otherwise the traveler pairs only (D6).
E2  VADER vs. review labels (scikit-learn metrics), segment level (binary) and review level (3 classes).
E3  Entity-masking ablation: the same entity-bearing traveler sentences translated without (A) and
    with (B) gazetteer masking; entity preservation, placeholder survival, fallback rate, BLEU.
E4  Gazetteer coverage: recall of gazetteer entries on the hand-labelled English entity mentions,
    all entries vs. only statistical-NER/dataset entries (i.e. without the EntityRuler seeds).

Run from the repo root:  .venv/bin/python -m scripts.evaluate [--force]

Docs relied on:
- NLTK BLEU:  https://www.nltk.org/api/nltk.translate.bleu_score.html
- NLTK chrF:  https://www.nltk.org/api/nltk.translate.chrf_score.html
- NLTK VADER: https://www.nltk.org/api/nltk.sentiment.vader.html
- scikit-learn metrics: https://scikit-learn.org/stable/modules/model_evaluation.html
  (confusion_matrix rows = true labels, columns = predicted labels;
   precision_recall_fscore_support(..., labels=..., zero_division=0))

Collaborating modules are imported lazily with importlib.import_module so tests can replace them
through sys.modules (scripts.nlp.nltk_part, scripts.mt.marian, scripts.mt.masking; interfaces in
docs/08-build-plan.md section 2.1).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import random
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable

from scripts.common import (
    BUILD_DIR,
    CACHE_DIR,
    CONTRACT_VERSION,
    DATA_OUT,
    DIRECTIONS,
    ROOT,
    Timer,
    env_int,
    git_commit,
    now_iso,
    read_json,
    write_json,
)

PAIRS_PATH = ROOT / "scripts" / "eval" / "traveler_pairs.json"
SAMPLE_PATH = BUILD_DIR / "sample.json"
TATOEBA_PATH = BUILD_DIR / "tatoeba_pairs.json"
GAZETTEER_PATH = DATA_OUT / "gazetteer.json"
OUT_PATH = DATA_OUT / "eval.json"
STAMP_DIR = CACHE_DIR / "eval"

SEGMENTS_PER_CLASS = 1000          # E2 segment level: up to 1,000 pos + 1,000 neg fields (balanced)
MAX_EXAMPLES = 12                  # eval.schema.json masking_ablation.examples maxItems
NER_SOURCES = {"ner", "dataset"}   # E4 "without EntityRuler" condition

# Source files whose content decides whether a rerun is needed (code part of the stamp).
CODE_FILES = [
    ROOT / "scripts" / "evaluate.py",
    ROOT / "scripts" / "nlp" / "nltk_part.py",
    ROOT / "scripts" / "mt" / "marian.py",
    ROOT / "scripts" / "mt" / "masking.py",
    ROOT / "requirements.txt",   # pinned nltk / scikit-learn / transformers versions change the numbers
]

# Same tolerant placeholder pattern as masking.unmask (section 2.1): XENT0X, "XENT 0 X", "xent0x".
PLACEHOLDER_RE = re.compile(r"XENT\s*(\d+)\s*X", re.IGNORECASE)
PLACEHOLDER_SRC_RE = re.compile(r"XENT(\d+)X")


# --------------------------------------------------------------------------- helpers

def _mod(name: str):
    """Import a collaborating module (sys.modules first, so tests can stub it)."""
    return importlib.import_module(name)


def split_direction(direction: str) -> tuple[str, str]:
    src, tgt = direction.split("-")
    return src, tgt


def foreign_lang(direction: str) -> str:
    src, tgt = split_direction(direction)
    return tgt if src == "en" else src


def norm(text: str) -> str:
    """Matching normal form: NFC, typographic apostrophes -> ', collapsed spaces, casefold."""
    t = unicodedata.normalize("NFC", text or "")
    t = t.replace("’", "'").replace("‘", "'").replace("ʼ", "'")
    t = re.sub(r"\s+", " ", t).strip()
    return t.casefold()


def contains_entity(output: str, entity: str) -> bool:
    """Gold entity string found verbatim in the output (case-insensitive, NFC, word boundaries)."""
    e = norm(entity)
    if not e:
        return False
    return re.search(r"(?<!\w)" + re.escape(e) + r"(?!\w)", norm(output)) is not None


def cap_items(items: list, cap: int, seed: int) -> list:
    """Deterministic seeded subset of at most `cap` items, original order kept."""
    if cap <= 0 or len(items) <= cap:
        return list(items)
    keep = sorted(random.Random(seed).sample(range(len(items)), cap))
    return [items[i] for i in keep]


def r3(x: float) -> float:
    return round(float(x), 3)


def share(num: int, den: int) -> float:
    return r3(num / den) if den else 0.0


class MemoTranslator:
    """Wraps marian.translate: translates each unique (direction, text) once and records all outputs.

    The record doubles as the raw MT output for masked inputs (needed for placeholder survival).
    marian.translate already has a disk cache; this avoids even the cache lookups between E1 and E3.
    """

    def __init__(self, translate: Callable[..., list[str]]):
        self._translate = translate
        self.memo: dict[tuple[str, str], str] = {}

    def __call__(self, texts: list[str], direction: str, *args, **kwargs) -> list[str]:
        texts = list(texts)
        missing = list(dict.fromkeys(t for t in texts if (direction, t) not in self.memo))
        if missing:
            outs = self._translate(missing, direction)
            if len(outs) != len(missing):
                raise RuntimeError(f"marian.translate returned {len(outs)} outputs for {len(missing)} inputs")
            for t, o in zip(missing, outs):
                self.memo[(direction, t)] = o
        return [self.memo[(direction, t)] for t in texts]


# --------------------------------------------------------------------------- E1 BLEU

def load_tatoeba(path: Path) -> tuple[dict | None, str | None]:
    """Returns (pairs_by_lang or None, reason when not usable)."""
    if not path.exists():
        return None, f"{path.name} not found"
    data = read_json(path)
    if data.get("skipped"):
        return None, data.get("reason") or "skipped"
    pairs = data.get("pairs") or {}
    if not any(pairs.get(lang) for lang in ("es", "it", "fr")):
        return None, "no Tatoeba pairs in file"
    return pairs, None


def run_bleu(pairs: list[dict], tatoeba: dict | None, translate: MemoTranslator, nltk_part,
             cap: int, seed: int) -> tuple[dict, list[str]]:
    traveler = cap_items(pairs, cap, seed)
    directions: dict[str, dict] = {}
    used_tatoeba = False
    for d in DIRECTIONS:
        src, tgt = split_direction(d)
        x = foreign_lang(d)
        t_src = [p[src] for p in traveler]
        t_ref = [p[tgt] for p in traveler]
        t_hyp = translate(t_src, d)
        trav_bleu = nltk_part.corpus_bleu_score(t_hyp, t_ref, tgt)
        tat = (tatoeba or {}).get(x) or []
        if tat:
            used_tatoeba = True
            tat = cap_items(tat, cap, seed)
            if src == "en":
                s_src, s_ref = [p["en"] for p in tat], [p["tgt"] for p in tat]
            else:  # X -> EN reuses the same pairs reversed
                s_src, s_ref = [p["tgt"] for p in tat], [p["en"] for p in tat]
            s_hyp = translate(s_src, d)
            directions[d] = {
                "bleu": nltk_part.corpus_bleu_score(s_hyp, s_ref, tgt),
                "chrf": nltk_part.corpus_chrf_score(s_hyp, s_ref, tgt),
                "n": len(tat),
                "test_set": "tatoeba",
                "traveler_bleu": trav_bleu,
            }
        else:
            directions[d] = {
                "bleu": trav_bleu,
                "chrf": nltk_part.corpus_chrf_score(t_hyp, t_ref, tgt),
                "n": len(traveler),
                "test_set": "traveler_pairs",
                "traveler_bleu": None,
            }
    notes: list[str] = []
    if used_tatoeba:
        notes.append(
            "Main BLEU set is Tatoeba (Helsinki-NLP/tatoeba_mt test, CC BY 2.0 FR); X->EN reuses the "
            "same pairs reversed. OPUS-MT was trained on OPUS data that can include Tatoeba sentences, "
            "so Tatoeba scores may be optimistic; the hand-written traveler pairs are reported alongside "
            "as an uncontaminated check.")
    block = {
        "test_set": "tatoeba+traveler_pairs" if used_tatoeba else "traveler_pairs",
        # Mirrors scripts.nlp.nltk_part._bleu_tokens / corpus_chrf_score after R2 #4/#5 (NFC, lowercase,
        # leading/trailing inverted marks split off).
        "tokenizer": ("BLEU: NFC + lowercase + nltk.word_tokenize (language-aware Punkt + Treebank; Romance "
                      "elisions and Spanish inverted marks split off). chrF: NFC + lowercase strings, NLTK chrF "
                      "(beta=3, character 1-6-grams, sentence-averaged)"),
        "smoothing": "SmoothingFunction().method1 (corpus_bleu, pooled n-gram counts)",
        "scale": "0-100",
        "directions": directions,
    }
    return block, notes


# --------------------------------------------------------------------------- E2 VADER

def classification_block(y_true: list[str], y_pred: list[str], labels: list[str], rule: str) -> dict:
    """sklearn metrics; rows of `confusion` = gold, columns = predicted, both in `labels` order."""
    n = len(y_true)
    if n == 0:
        zero = {"precision": 0.0, "recall": 0.0, "f1": 0.0, "support": 0}
        return {"labels": labels, "rule": rule, "n": 0, "accuracy": 0.0, "macro_f1": 0.0,
                "confusion": [[0] * len(labels) for _ in labels],
                "per_label": {lab: dict(zero) for lab in labels}}
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        "labels": labels,
        "rule": rule,
        "n": n,
        "accuracy": r3(accuracy_score(y_true, y_pred)),
        "macro_f1": r3(sum(f) / len(labels)),   # == f1_score(average="macro", labels=labels)
        "confusion": [[int(v) for v in row] for row in cm.tolist()],
        "per_label": {
            lab: {"precision": r3(p[i]), "recall": r3(r[i]), "f1": r3(f[i]), "support": int(s[i])}
            for i, lab in enumerate(labels)
        },
    }


def run_vader(sample: dict, nltk_part, seed: int) -> dict:
    reviews = sample["reviews"]
    pos_pool = [r["positive_text"] for r in reviews if r["positive_text"].strip()]
    neg_pool = [r["negative_text"] for r in reviews if r["negative_text"].strip()]
    k = min(SEGMENTS_PER_CLASS, len(pos_pool), len(neg_pool))
    rng = random.Random(seed)
    pos_s = rng.sample(pos_pool, k)
    neg_s = rng.sample(neg_pool, k)
    t_pos = float(nltk_part.VADER_POS)
    t_neg = float(nltk_part.VADER_NEG)

    y_true = ["pos"] * k + ["neg"] * k
    y_pred = ["pos" if nltk_part.vader(t)["compound"] >= t_pos else "neg" for t in pos_s + neg_s]
    segment = classification_block(
        y_true, y_pred, ["neg", "pos"],
        f"compound >= {t_pos} -> pos, else neg (field level, balanced: {k} Positive_Review + {k} "
        f"Negative_Review fields, seed {seed})")

    r_true, r_pred = [], []
    for r in reviews:
        text = (r["positive_text"] + " " + r["negative_text"]).strip()
        r_true.append(r["score_label"])
        r_pred.append(nltk_part.vader_label(nltk_part.vader(text)["compound"]))
    review = classification_block(
        r_true, r_pred, ["neg", "neu", "pos"],
        f"compound >= {t_pos} pos, <= {t_neg} neg, else neu (VADER on positive_text + ' ' + negative_text)")
    bands = sample.get("params", {}).get("score_bands")
    if bands:
        review["score_bands"] = {"neg_below": bands["neg_below"], "pos_at_or_above": bands["pos_at_or_above"]}
    return {"thresholds": {"pos": t_pos, "neg": t_neg}, "segment_level": segment, "review_level": review}


# --------------------------------------------------------------------------- E3 masking ablation

def placeholder_counts(masked_src: str, raw_output: str) -> tuple[int, int]:
    """(placeholders in the masked source, how many came back exactly once in the raw MT output)."""
    ids = PLACEHOLDER_SRC_RE.findall(masked_src)
    found = [m for m in PLACEHOLDER_RE.findall(raw_output)]
    ok = sum(1 for i in ids if found.count(i) == 1)
    return len(ids), ok


def _gold_spans(source: str, gold_src: list[str]) -> list[tuple[int, int]]:
    """Character spans of the gold source-language entity strings in the NFC source (case-insensitive)."""
    spans = []
    for g in gold_src:
        g = unicodedata.normalize("NFC", g)
        for m in re.finditer(r"(?<!\w)" + re.escape(g) + r"(?!\w)", source, re.IGNORECASE):
            spans.append((m.start(), m.end()))
    return spans


def partial_masks(source: str, gold_src: list[str], masking, entries: list[dict]) -> list[tuple[str, str, str]]:
    """Masked spans that do not coincide with a gold source-language name.

    Returns [(gold name as written in the source, masked text, kind)] with kind
      "partial" - the masked span lies inside the gold name ('Güell' inside 'Park Güell'),
      "wider"   - the masked span contains the gold name plus extra words ('il Duomo' for 'Duomo'),
      "crossing" - the spans overlap otherwise.
    Uses masking.find_entities (offsets into the NFC text), the same matcher the app uses. Since W3c
    find_entities returns every matched span with a "mask" flag (mask:false spans win the longest match
    and block shorter masked ones); only spans that masking.mask() really replaces are compared here.
    """
    src = unicodedata.normalize("NFC", source)
    found = [f for f in masking.find_entities(src, entries) if f.get("mask", True)]
    out = []
    for gs, ge in _gold_spans(src, gold_src):
        for f in found:
            fs, fe = f["start"], f["end"]
            if fs < ge and fe > gs and (fs, fe) != (gs, ge):
                kind = "partial" if gs <= fs and fe <= ge else ("wider" if fs <= gs and ge <= fe else "crossing")
                out.append((src[gs:ge], f["text"], kind))
    return out


def _comment(gold: list[str], gold_src: list[str], out_a: str, out_b: str, fallback: bool,
             spans: list[tuple[str, str, str]]) -> str:
    if fallback:
        return "A placeholder was lost or duplicated, so the unmasked translation was used (fallback)."
    kept_a = {g for g in gold if contains_entity(out_a, g)}
    kept_b = {g for g in gold if contains_entity(out_b, g)}
    lost = ", ".join(sorted(kept_a - kept_b))
    partial = [(w, p) for w, p, k in spans if k != "wider"]
    wider = [(w, p) for w, p, k in spans if k == "wider"]
    if partial:
        what = "; ".join(f"'{part}' inside '{whole}'" for whole, part in partial)
        if lost:
            return (f"Only part of the name was masked ({what}), so the model rewrote the rest and the "
                    f"expected name was lost: {lost}.")
        return f"Only part of the name was masked ({what}); the wording around it changed."
    if wider:
        what = "; ".join(f"'{part}' for '{whole}'" for whole, part in wider)
        return (f"The masked span included extra words ({what}), which were copied into the output "
                "untranslated.")
    if kept_b - kept_a:
        return "Masking kept the expected name: " + ", ".join(sorted(kept_b - kept_a)) + "."
    if lost:
        if any(contains_entity(out_b, s) for s in gold_src):
            return "Masking copied the source form instead of the expected target-language name: " + lost + "."
        return "The expected name was lost in the masked translation: " + lost + "."
    return "Same entities preserved; the wording around them changed."


def run_ablation(pairs: list[dict], entries: list[dict], translate: MemoTranslator, nltk_part, masking,
                 cap: int, seed: int) -> tuple[dict, dict]:
    """Returns (masking_ablation block, diagnostics). Diagnostics are not part of the contract; they
    feed a plain-language note: per source language, how many test sentences had a gold name only
    partly masked (e.g. 'Güell' masked inside 'Park Güell')."""
    test = cap_items([p for p in pairs if p["entities"]["en"]], cap, seed)
    rows: dict[str, dict] = {}
    candidates: dict[str, list[tuple[int, dict]]] = {}
    partial_by_lang: dict[str, int] = {}
    wider_by_lang: dict[str, int] = {}
    partial_names: dict[str, None] = {}
    wider_names: dict[str, None] = {}
    for d in DIRECTIONS:
        src, tgt = split_direction(d)
        partial = [partial_masks(p[src], p["entities"][src], masking, entries) for p in test]
        if src not in partial_by_lang:
            partial_by_lang[src] = sum(1 for x in partial if any(k != "wider" for _, _, k in x))
            wider_by_lang[src] = sum(1 for x in partial if any(k == "wider" for _, _, k in x))
            for x in partial:
                for whole, part, kind in x:
                    if kind == "wider":
                        wider_names.setdefault(f"'{part}' for '{whole}'", None)
                    else:
                        partial_names.setdefault(f"'{part}' in '{whole}'", None)
        sources = [p[src] for p in test]
        refs = [p[tgt] for p in test]
        out_a = translate(sources, d)
        items = masking.translate_with_masking(sources, d, entries, translate)
        out_b = [it["output"] for it in items]

        n_ent = kept_a = kept_b = 0
        ph_total = ph_ok = fallbacks = 0
        cands = []
        for p, a, it, part in zip(test, out_a, items, partial):
            gold = p["entities"][tgt]
            n_ent += len(gold)
            kept_a += sum(contains_entity(a, g) for g in gold)
            kept_b += sum(contains_entity(it["output"], g) for g in gold)
            fb = bool(it.get("fallback"))
            fallbacks += fb
            masked_src = it.get("masked", p[src])
            if PLACEHOLDER_SRC_RE.search(masked_src):
                raw = translate([masked_src], d)[0]
                tot, ok = placeholder_counts(masked_src, raw)
                ph_total += tot
                ph_ok += ok
            if a.strip() != it["output"].strip():
                diff = sum(contains_entity(it["output"], g) for g in gold) - sum(contains_entity(a, g) for g in gold)
                priority = 0 if diff != 0 else (1 if fb else 2)
                cands.append((priority, {
                    "direction": d, "source": p[src], "unmasked": a, "masked": it["output"],
                    "comment": _comment(gold, p["entities"][src], a, it["output"], fb, part)}))
        candidates[d] = sorted(cands, key=lambda c: c[0])
        rows[d] = {
            "n": len(test),
            "n_entities": n_ent,
            "entity_preservation_unmasked": share(kept_a, n_ent),
            "entity_preservation_masked": share(kept_b, n_ent),
            "placeholder_survival": share(ph_ok, ph_total),
            "fallback_rate": share(fallbacks, len(test)),
            "bleu_unmasked": nltk_part.corpus_bleu_score(out_a, refs, tgt) if test else None,
            "bleu_masked": nltk_part.corpus_bleu_score(out_b, refs, tgt) if test else None,
        }

    # Up to 12 examples, round-robin over directions, most informative first (entity count changed).
    examples: list[dict] = []
    depth = 0
    while len(examples) < MAX_EXAMPLES and any(depth < len(c) for c in candidates.values()):
        for d in DIRECTIONS:
            if depth < len(candidates[d]) and len(examples) < MAX_EXAMPLES:
                examples.append(candidates[d][depth][1])
        depth += 1

    diagnostics = {"n_sentences": len(test), "partial_by_lang": partial_by_lang,
                   "partial_names": list(partial_names), "wider_by_lang": wider_by_lang,
                   "wider_names": list(wider_names)}
    return {
        "test_set": "traveler_pairs (hand-written, entity-bearing)",
        "n_sentences": len(test),
        "metric_note": (
            "Entity preservation = share of gold target-language entity strings found verbatim in the "
            "output (case-insensitive, word boundaries). A = plain translation; B = gazetteer masking "
            "with XENTnX placeholders, restored after translation, falling back to A's translation of the "
            "unmasked sentence when a placeholder is lost or duplicated. Placeholder survival = share of "
            "placeholders that came back exactly once. Same sentences and model in both conditions."),
        "directions": rows,
        "examples": examples,
    }, diagnostics


# --------------------------------------------------------------------------- E4 gazetteer coverage

def run_coverage(pairs: list[dict], gazetteer: dict) -> dict:
    entries = gazetteer.get("entries", [])

    def names(subset: list[dict]) -> set[str]:
        out = set()
        for e in subset:
            out.add(norm(e["text"]))
            if e.get("canonical"):
                out.add(norm(e["canonical"]))
        return out

    all_names = names(entries)
    ner_names = names([e for e in entries if e.get("source") in NER_SOURCES])
    mentions = [m for p in pairs for m in p["entities"]["en"]]
    hit_all = sum(norm(m) in all_names for m in mentions)
    hit_ner = sum(norm(m) in ner_names for m in mentions)
    stats = gazetteer.get("stats", {})
    by_label = stats.get("by_label")
    if by_label is None:
        by_label = {}
        for e in entries:
            by_label[e["label"]] = by_label.get(e["label"], 0) + 1
    return {
        "n_entries": int(stats.get("n_entries", len(entries))),
        "by_label": {k: int(v) for k, v in by_label.items()},
        "test_mentions": len(mentions),
        "recall_with_ruler": share(hit_all, len(mentions)),
        "recall_ner_only": share(hit_ner, len(mentions)),
    }


# --------------------------------------------------------------------------- stamp + main

# Top-level keys that change on every producer run without changing the data (fetch_tatoeba rewrites
# its "skipped" file with a fresh generated_at on every build; build_nlp --force rewrites gazetteer.json
# with a new generated_at). Hashing them made every build rerun E1-E4 (W3a open issue).
VOLATILE_KEYS = ("generated_at", "git_commit")


def input_fingerprint(path: Path) -> bytes:
    """Bytes that identify the *content* of an input file.

    JSON objects are re-serialised canonically (sorted keys) without VOLATILE_KEYS, so a producer that
    rewrites identical data with a new timestamp does not invalidate the stamp. Non-JSON or unreadable
    files fall back to their raw bytes; a missing file hashes as a fixed marker.
    """
    if not path.exists():
        return b"<missing>"
    raw = path.read_bytes()
    try:
        obj = json.loads(raw)
    except ValueError:
        return raw
    if isinstance(obj, dict):
        obj = {k: v for k, v in obj.items() if k not in VOLATILE_KEYS}
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def compute_stamp(paths: dict[str, Path], params: dict) -> str:
    h = hashlib.sha256()
    for f in CODE_FILES:
        h.update(str(f.relative_to(ROOT)).encode())
        h.update(f.read_bytes() if f.exists() else b"<missing>")
    for key in sorted(paths):
        h.update(key.encode())
        h.update(input_fingerprint(paths[key]))
    h.update(json.dumps(params, sort_keys=True).encode())
    return h.hexdigest()


def build_eval(pairs_doc: dict, sample: dict, gazetteer: dict, tatoeba: dict | None, tatoeba_reason: str | None,
               cap: int, seed: int) -> dict:
    nltk_part = _mod("scripts.nlp.nltk_part")
    marian = _mod("scripts.mt.marian")
    masking = _mod("scripts.mt.masking")
    pairs = pairs_doc["pairs"]
    translate = MemoTranslator(marian.translate)
    timing: dict[str, float] = {}

    with Timer("evaluate:bleu") as t:
        bleu, notes = run_bleu(pairs, tatoeba, translate, nltk_part, cap, seed)
    timing["bleu"] = round(t.elapsed, 1)
    if tatoeba is None:
        n = len(cap_items(pairs, cap, seed))
        if tatoeba_reason == "HF_TOKEN not set":
            notes.insert(0, f"HF_TOKEN not set: Tatoeba skipped; BLEU on {n} hand-written traveler pairs.")
        else:
            notes.insert(0, f"Tatoeba not used ({tatoeba_reason}); BLEU on {n} hand-written traveler pairs.")
        notes.append("The traveler pairs and their references were written by the project team, so they "
                     "reflect one acceptable translation each; BLEU penalises other valid wordings.")
    notes.append("BLEU is NLTK corpus_bleu on NFC-normalised, lowercased nltk.word_tokenize tokens (4-gram, "
                 "pooled counts, smoothing method1). chrF is NLTK chrF (beta=3, sentence-averaged) on "
                 "NFC-normalised, lowercased text; unlike sacreBLEU's chrF it averages per-sentence scores. "
                 "Neither is directly comparable with the sacreBLEU scores on the model cards.")
    notes.append("Scores come from the PyTorch Helsinki-NLP models run at build time; the browser uses the "
                 "8-bit quantized Xenova ONNX ports of the same models, whose output can differ slightly.")

    with Timer("evaluate:vader") as t:
        vader = run_vader(sample, nltk_part, seed)
    timing["vader"] = round(t.elapsed, 1)
    notes.append("VADER is an English lexicon; the reviews are English, so E2 measures VADER itself, not "
                 "translation. In the app, ES/IT/FR input is scored on its English translation (pivot).")
    notes.append("E2 segment level is field level: each item is one whole Positive_Review or Negative_Review "
                 "field. The 515K corpus ships without sentence punctuation (no . ! ? or commas), so fields "
                 "cannot be split into sentences and VADER gets no help from punctuation emphasis such as "
                 "'!'.")

    with Timer("evaluate:ablation") as t:
        ablation, diag = run_ablation(pairs, gazetteer.get("entries", []), translate, nltk_part, masking,
                                      cap, seed)
    timing["ablation"] = round(t.elapsed, 1)
    if any(diag["partial_by_lang"].values()):
        counts = ", ".join(f"{lang.upper()} {k}" for lang, k in diag["partial_by_lang"].items())
        names = "; ".join(diag["partial_names"][:4])
        notes.append(
            f"E3 partial masking: in a few of the {diag['n_sentences']} test sentences the masker protected "
            f"only part of a multi-word name (sentences per source language: {counts}; e.g. {names}). "
            "The gazetteer has no entry for the full name as written, so a shorter masked entry inside it "
            "matched; the model sees half a name and may reorder or translate the rest, which can lose the "
            "name in condition B.")
    if any(diag["wider_by_lang"].values()):
        counts = ", ".join(f"{lang.upper()} {k}" for lang, k in diag["wider_by_lang"].items())
        names = "; ".join(diag["wider_names"][:4])
        notes.append(
            f"E3 wide masks: some gazetteer entries include a leading article, so the article is masked "
            f"with the name and copied untranslated (sentences per source language: {counts}; e.g. {names}).")
    notes.append("Masking copies the source spelling of a protected name into the output; when the expected "
                 "target form differs (Eiffel Tower -> Torre Eiffel), masking can lower entity preservation. "
                 "Gazetteer entries with a translatable common noun are therefore mask:false (highlight only) "
                 "and are left to the model in both conditions.")

    with Timer("evaluate:coverage") as t:
        coverage = run_coverage(pairs, gazetteer)
    timing["coverage"] = round(t.elapsed, 1)
    notes.append("Gazetteer coverage counts an English gold mention as covered when a gazetteer entry (text or "
                 "canonical name) equals it exactly, ignoring case; 'NER only' keeps entries with source "
                 "ner or dataset, i.e. without the hand-made EntityRuler seed list.")

    models = {
        d: {
            "build": marian.model_label(d),
            "browser": f"{marian.BROWSER_IDS[d]}@{marian.BROWSER_REVISIONS[d]} q8",
        }
        for d in DIRECTIONS
    }
    return {
        "version": CONTRACT_VERSION,
        "generated_at": now_iso(),
        "git_commit": git_commit(),
        "notes": notes,
        "models": models,
        "bleu": bleu,
        "vader": vader,
        "masking_ablation": ablation,
        "gazetteer_coverage": coverage,
        "timing_seconds": timing,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run evaluation experiments E1-E4 and write eval.json.")
    ap.add_argument("--force", action="store_true", help="rerun even if inputs and code are unchanged")
    ap.add_argument("--pairs", type=Path, default=PAIRS_PATH)
    ap.add_argument("--sample", type=Path, default=SAMPLE_PATH)
    ap.add_argument("--gazetteer", type=Path, default=GAZETTEER_PATH)
    ap.add_argument("--tatoeba", type=Path, default=TATOEBA_PATH)
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    ap.add_argument("--stamp-dir", type=Path, default=STAMP_DIR)
    ap.add_argument("--max-pairs", type=int, default=env_int("EVAL_MAX_PAIRS", 200),
                    help="cap per direction for every test set (env EVAL_MAX_PAIRS, default 200)")
    ap.add_argument("--seed", type=int, default=env_int("SEED", 2026))
    args = ap.parse_args(argv)

    with Timer("evaluate"):
        for label, p in (("traveler pairs", args.pairs), ("review sample", args.sample),
                         ("gazetteer", args.gazetteer)):
            if not p.exists():
                print(f"[evaluate] ERROR: {label} not found: {p}", file=sys.stderr)
                return 1

        paths = {"pairs": args.pairs, "sample": args.sample, "gazetteer": args.gazetteer, "tatoeba": args.tatoeba}
        params = {"max_pairs": args.max_pairs, "seed": args.seed, "contract": CONTRACT_VERSION}
        stamp = compute_stamp(paths, params)
        stamp_file = args.stamp_dir / "stamp.json"
        if not args.force and args.out.exists() and stamp_file.exists():
            try:
                if read_json(stamp_file).get("stamp") == stamp:
                    print(f"[evaluate] up to date, skipping ({args.out}); use --force to rerun")
                    return 0
            except (OSError, ValueError):
                pass

        tatoeba, reason = load_tatoeba(args.tatoeba)
        result = build_eval(read_json(args.pairs), read_json(args.sample), read_json(args.gazetteer),
                            tatoeba, reason, args.max_pairs, args.seed)
        write_json(args.out, result, schema="eval")
        args.stamp_dir.mkdir(parents=True, exist_ok=True)
        stamp_file.write_text(json.dumps({"stamp": stamp, "generated_at": result["generated_at"]}),
                              encoding="utf-8")
        print(f"[evaluate] wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
