"""spaCy part of the build (owner: spacy-expert).  Build time only; spaCy never runs in the browser.

Interface fixed by docs/08-build-plan.md section 2.1.  Pure functions: no file writes.

Official docs relied on:
- EntityRuler:        https://spacy.io/api/entityruler , https://spacy.io/usage/rule-based-matching#entityruler
- nlp.pipe:           https://spacy.io/api/language#pipe
- Noun chunks:        https://spacy.io/usage/linguistic-features#noun-chunks
- Dependency parse:   https://spacy.io/usage/linguistic-features#dependency-parse
- displaCy:           https://spacy.io/usage/visualizers
- Models:             https://spacy.io/models
"""
from __future__ import annotations

import json
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from typing import Callable, Iterable

import spacy
from spacy import displacy

ROOT = Path(__file__).resolve().parent.parent.parent

MODELS = {
    "en": "en_core_web_sm",
    "es": "es_core_news_sm",
    "it": "it_core_news_sm",
    "fr": "fr_core_news_sm",
}
PATTERNS_PATH = ROOT / "scripts/nlp/entity_patterns.json"

POS_T = 0.05
NEG_T = -0.05
RULER_LABELS = ("BRAND", "LANDMARK", "TRANSPORT")
NER_LABELS = ("GPE", "LOC", "FAC", "ORG", "PERSON", "NORP")
# Statistical NER labels allowed into the gazetteer (PERSON/NORP are not names worth protecting).
GAZETTEER_NER_LABELS = ("GPE", "LOC", "FAC", "ORG")
# Labels whose surface forms have exonyms in ES/IT/FR (Milan -> Milano): highlight only, no masking.
NO_MASK_NER_LABELS = ("GPE", "LOC")
UPOS = {"ADJ", "ADP", "ADV", "AUX", "CCONJ", "DET", "INTJ", "NOUN", "NUM", "PART", "PRON",
        "PROPN", "PUNCT", "SCONJ", "SYM", "VERB", "X"}

# Generic words that make useless aspects / entities.
GENERIC_ASPECTS = {
    "it", "everything", "nothing", "something", "anything", "hotel", "place", "thing", "stay", "time",
    "night", "day", "lot", "bit", "way", "one", "people", "other", "others", "need", "part", "end", "side",
    "area", "location", "point", "week", "weekend", "month", "year", "hour", "minute", "couple", "kind",
    "type", "reason", "problem", "issue", "star", "booking", "hotel's", "trip", "visit", "review",
}
GENERIC_ADJ = {"other", "same", "few", "many", "next", "last", "first", "own", "much", "more", "most",
               "such", "several", "whole", "only", "main", "available", "able", "sure", "late", "early"}
GENERIC_NER = {
    "hotel", "metro", "airport", "station", "city", "center", "centre", "street", "room", "bed", "tv",
    "wifi", "wi-fi", "breakfast", "staff", "booking", "booking.com", "expedia", "tripadvisor", "europe",
    "the", "it", "we", "i", "us", "uk", "eu", "ok", "n/a", "na", "ac", "a/c", "b&b", "pm", "am",
    "reception", "lobby", "bar", "restaurant", "check", "taxi", "bus", "train", "tram", "english",
    "don", "couldn", "didn", "wasn", "isn", "doesn", "wouldn", "shouldn", "aren", "weren", "hasn", "haven",
    "wireless", "dome", "gm", "xl", "tlc", "cnn", "agatha",
}
NER_ORG_MIN_LEN = 4          # statistical ORG/FAC strings shorter than this are acronym noise (XL, GM, TLC)
NER_ORG_MIN_COUNT = 5

# --- HOTEL names from the dataset (W2b: R4 #3/#4, R5 #1/#2) ---------------------------------------
# The upstream parquet lost non-ASCII letters ("H tel", "Op ra").  Repair the frequent ones; drop any name that
# still contains a lowercase fragment token (a lowercase word that is not a function word).
MOJIBAKE_REPAIRS = [
    (re.compile(r"\bH tel\b"), "H\u00f4tel"),
    (re.compile(r"\b[E\u00c9]?lys es\b"), "\u00c9lys\u00e9es"),
    (re.compile(r"\b[E\u00c9]?lys e\b"), "\u00c9lys\u00e9e"),
    (re.compile(r"\bOp ra\b"), "Op\u00e9ra"),
    (re.compile(r"\bVend me\b"), "Vend\u00f4me"),
    (re.compile(r"\bTrocad ro\b"), "Trocad\u00e9ro"),
    (re.compile(r"\bOrl ans\b"), "Orl\u00e9ans"),
    (re.compile(r"\bLi ge\b"), "Li\u00e8ge"),
    (re.compile(r"\bGr cia\b"), "Gr\u00e0cia"),
    (re.compile(r"\bCol n\b"), "Col\u00f3n"),
    (re.compile(r"\bBarcel\b"), "Barcel\u00f3"),        # "Barcel Raval" -> "Barcel\u00f3 Raval" (hotel brand + district)
]
HOTEL_FUNCTION_WORDS = {
    "de", "du", "la", "le", "les", "des", "et", "by", "a", "el", "al", "di", "da", "of", "the", "and", "in", "on",
    "y", "del", "der", "von", "am", "an", "at", "dei", "delle", "della", "ex", "sur", "sous", "aux", "au", "en",
    "d", "l", "s", "i", "e", "i", "con", "para", "il", "lo", "un", "una", "sul", "alla", "al", "dos", "las", "los",
}
# Words that make a hotel name generic ("Vice Versa", "Grand Hotel"): all-generic names are highlight-only.
HOTEL_COMMON_WORDS = {
    "hotel", "h\u00f4tel", "hostel", "hostal", "hotels", "hoteles", "spa", "inn", "suites", "suite", "apartments",
    "apartment", "apartamentos", "residence", "r\u00e9sidence", "central", "grand", "royal", "palace", "plaza", "park",
    "city", "center", "centre", "best", "one", "two", "three", "six", "uno", "duo", "sky", "hub", "bar", "vice",
    "versa", "boutique", "design", "luxury", "resort", "bed", "breakfast", "rooms", "room", "club", "house",
    "home", "star", "stars", "new", "old", "blue", "red", "green", "white", "black", "gold",
    "golden", "silver", "paris", "barcelona", "milan", "milano", "barcelona\u2019s", "europe", "european",
    "est", "nord", "sud", "ouest", "norte", "sur", "este", "oeste", "nuevo", "nouveau", "nova", "mar", "sea",
}
HOTEL_MIN_CHARS = 4
HOTEL_MASK_MIN_COUNT = 3     # single-token names need this many reviews to be masked


def repair_hotel_name(name: str) -> str | None:
    """Repair accent-dropped dataset names (``H tel`` -> ``H\u00f4tel``); None if a fragment remains (drop it)."""
    name = _WS.sub(" ", name).strip()
    for rx, rep in MOJIBAKE_REPAIRS:
        name = rx.sub(rep, name)
    for tok in name.split():
        if tok.isalpha() and tok.islower() and tok not in HOTEL_FUNCTION_WORDS:
            return None
    return name


def _informative_tokens(name: str) -> list[str]:
    toks = re.findall(r"[^\W_]+(?:['\u2019-][^\W_]+)*", name, flags=re.UNICODE)
    return [t for t in toks if len(t) >= 2 and t.lower() not in HOTEL_FUNCTION_WORDS]


def hotel_entry_ok(name: str, count: int, lowercase_seen: Counter | None = None) -> tuple[bool, bool]:
    """(keep, mask) for one dataset hotel name.

    keep=False: too short / no informative token (``Le A``).  mask=False (highlight only): only common words
    (``Vice Versa``, ``Grand Hotel``), or a single token seen in fewer than HOTEL_MASK_MIN_COUNT reviews.
    """
    toks = _informative_tokens(name)
    if len(name) < HOTEL_MIN_CHARS or not toks:
        return False, False
    lc = lowercase_seen or {}
    common = all(t.lower() in HOTEL_COMMON_WORDS or lc.get(t.lower(), 0) >= COMMON_WORD_MIN_LOWERCASE
                 for t in toks)
    if common:
        return True, False
    if len(toks) < 2 and count < HOTEL_MASK_MIN_COUNT:
        return True, False
    return True, True
# A statistical-NER string is a capitalised common word ("Location", "Rooms", "Nice") when its tokens
# also occur in lowercase this many times in the same corpus.
COMMON_WORD_MIN_LOWERCASE = 3


# --------------------------------------------------------------------------- patterns

_PATTERN_CACHE: dict[str, list[dict]] = {}


def load_patterns(path: Path | None = None) -> list[dict]:
    """Read entity_patterns.json (cached). Each item: label, pattern, city, mask, canonical?, lang?."""
    p = Path(path or PATTERNS_PATH)
    key = str(p)
    if key not in _PATTERN_CACHE:
        _PATTERN_CACHE[key] = json.loads(p.read_text(encoding="utf-8"))["patterns"]
    return _PATTERN_CACHE[key]


def _pattern_lookup() -> dict[str, dict]:
    """lower-cased surface -> pattern dict (first wins)."""
    out: dict[str, dict] = {}
    for p in load_patterns():
        if isinstance(p["pattern"], str):
            out.setdefault(p["pattern"].lower(), p)
    return out


# --------------------------------------------------------------------------- pipeline

def load(lang: str = "en", with_ruler: bool = True) -> spacy.Language:
    """Load the *_sm model; add an EntityRuler before ``ner`` (patterns win, NER fills the rest).

    https://spacy.io/api/entityruler  -  phrase_matcher_attr=LOWER makes string patterns case-insensitive.
    Patterns tagged with another ``lang`` are skipped; ``canonical`` is stored as the ruler ``id``
    (available as ``ent.ent_id_``).
    """
    nlp = spacy.load(MODELS[lang])
    if with_ruler:
        ruler = nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER"})
        pats = []
        for p in load_patterns():
            if p.get("lang") not in (None, "any", lang):
                continue
            item = {"label": p["label"], "pattern": p["pattern"]}
            if p.get("canonical"):
                item["id"] = p["canonical"]
            pats.append(item)
        ruler.add_patterns(pats)
    return nlp


def model_id(nlp) -> str:
    """e.g. 'en_core_web_sm-3.8.0' (from nlp.meta)."""
    m = nlp.meta
    return f"{m['lang']}_{m['name']}-{m['version']}"


# --------------------------------------------------------------------------- helpers

_WS = re.compile(r"\s+")

# --------------------------------------------------------------------------- leading articles (W3c-SPACY-2)
# A gazetteer text that starts with a determiner ("the Westin", "il Duomo", "la Barceloneta") makes masking copy the
# article untranslated.  Strip it so the MT model translates the article; keep it only for names that are always
# written with it (official proper names).  https://spacy.io/api/entityruler (patterns are plain strings here).
_ARTICLE_RX = re.compile(r"^(the|il|lo|la|le|l['\u2019]|el|los|las|gli|i|les|un|una|une)(?:\s+|(?<=['\u2019]))",
                         re.IGNORECASE)
# Names always written with their article (casefolded; prefix match on a word boundary).  Kept on purpose:
#   La Rambla (+ de Catalunya, Las Ramblas, Les Rambles), La Boqueria, La Pedrera, El Born, El Prat, L'Eixample
#   (Barcelona proper names); Le Marais, La Defense/Defense, Les Invalides (Paris); Le Meridien/Meridien (brand).
KEEP_ARTICLE_NAMES = (
    "la rambla", "las ramblas", "les rambles", "la boqueria", "la pedrera", "el born", "el prat",
    "l'eixample", "l\u2019eixample", "le marais", "la d\u00e9fense", "la defense", "les invalides",
    "le m\u00e9ridien", "le meridien",
)
HOTEL_STRIP_ARTICLES = ("the",)   # dataset hotel names: only English "The"; "Le Meurice" / "La Villa Maillot" are official


def strip_leading_article(text: str, only: tuple[str, ...] | None = None) -> str:
    """Remove one leading determiner unless the name is in KEEP_ARTICLE_NAMES.

    ``only`` restricts which articles may be stripped (hotel names use HOTEL_STRIP_ARTICLES).  An all-caps token
    ("UNA Hotels") is a brand, not the article.  The remainder must keep >= 2 characters starting with a letter/digit.
    """
    t = _WS.sub(" ", text).strip()
    m = _ARTICLE_RX.match(t)
    if not m:
        return t
    tok = m.group(1)
    letters = tok.rstrip("'\u2019")
    if len(letters) > 1 and letters.isupper():
        return t
    if only is not None and tok.lower() not in only:
        return t
    low = t.casefold()
    if any(low == k or low.startswith(k + " ") for k in KEEP_ARTICLE_NAMES):
        return t
    rest = t[m.end():].strip()
    if len(rest) < 2 or not rest[0].isalnum():
        return t
    return rest



def _norm_ent_text(text: str) -> str:
    t = _WS.sub(" ", text).strip(" \t\n\r.,;:!?\"'()[]")
    t = re.sub(r"^(a|an)\s+", "", t, flags=re.I)
    return strip_leading_article(t)


def _ner_ok(text: str) -> bool:
    if not (2 <= len(text) <= 80):
        return False
    if not text[0].isupper() and not text[0].isdigit():
        return False
    if not any(c.isalpha() for c in text):
        return False
    if text.lower() in GENERIC_NER:
        return False
    if all(w.lower() in GENERIC_NER for w in text.split()):
        return False
    return True


def _aspect_of(chunk) -> str | None:
    """Reduce a noun chunk to a lemmatized, determiner-free aspect ('the breakfast buffet' -> 'breakfast buffet').

    Keeps the root noun and its left ``compound`` nouns; drops adjectives, determiners, pronouns,
    possessives, proper nouns and generic words.  https://spacy.io/usage/linguistic-features#noun-chunks
    """
    root = chunk.root
    if root.pos_ != "NOUN":
        return None
    parts = [t for t in root.lefts if t.dep_ == "compound" and t.pos_ == "NOUN" and t.i >= chunk.start]
    parts.sort(key=lambda t: t.i)
    words = [t.lemma_.lower() for t in parts] + [root.lemma_.lower()]
    if any(not w.isalpha() or len(w) < 3 for w in words):
        return None
    if words[-1] in GENERIC_ASPECTS:
        return None
    return " ".join(words)


def _pairs_in_sentence(doc) -> list[tuple[int, str, str]]:
    """(token index of adjective, modifier lemma, head noun lemma) via amod and acomp/attr + copula.

    https://spacy.io/usage/linguistic-features#dependency-parse
    """
    out = []
    for tok in doc:
        if tok.pos_ != "ADJ":
            continue
        rel = tok
        # "clean and comfortable bed": propagate through conj to the first adjective's relation
        if tok.dep_ == "conj" and tok.head.pos_ == "ADJ":
            rel = tok.head
        noun = None
        if rel.dep_ == "amod" and rel.head.pos_ == "NOUN":
            noun = rel.head
        elif rel.dep_ in ("acomp", "attr", "oprd") and rel.head.pos_ in ("AUX", "VERB"):
            verb = rel.head
            subs = [c for c in verb.children if c.dep_ in ("nsubj", "nsubjpass")]
            if not subs and verb.dep_ == "conj":           # "X was big and was clean"
                subs = [c for c in verb.head.children if c.dep_ in ("nsubj", "nsubjpass")]
            if subs and subs[0].pos_ == "NOUN":
                noun = subs[0]
        if noun is None:
            continue
        mod = tok.lemma_.lower()
        if not mod.isalpha() or mod in GENERIC_ADJ or len(mod) < 3:
            continue
        head = noun.lemma_.lower()
        if not head.isalpha() or len(head) < 3 or head in GENERIC_ASPECTS:
            continue
        if any(c.dep_ == "neg" for c in tok.children) or any(c.dep_ == "neg" for c in rel.head.children if rel.dep_ != "amod"):
            mod = "not " + mod
        out.append((tok.i, mod, head))
    return out


# --------------------------------------------------------------------------- corpus analysis

def analyze_corpus(nlp, reviews: list[dict], sentiment_fn: Callable[[str], float],
                   batch_size: int = 256, n_process: int = 1) -> dict:
    """Run the pipeline over both review fields and aggregate per city.

    Returns ``{"cities": {city: <insights spacy block>}, "entity_counts": {(text, label, city): n}}``.
    ``sentiment_fn(sentence_text) -> compound`` (VADER from nltk_part in production; a stub in tests).
    nlp.pipe with as_tuples=True: https://spacy.io/api/language#pipe
    """
    def stream():
        for r in reviews:
            for field, key in (("positive", "positive_text"), ("negative", "negative_text")):
                txt = (r.get(key) or "").strip()
                if txt:
                    yield txt, (r["city"], field)

    sent_cache: dict[str, float] = {}
    lowercase_seen: Counter = Counter()                             # lowercase-token frequency

    def senti(text: str) -> float:
        v = sent_cache.get(text)
        if v is None:
            v = float(sentiment_fn(text))
            sent_cache[text] = v
        return v

    lookup = _pattern_lookup()
    ent_counts: dict[tuple, Counter] = defaultdict(Counter)       # (city, kind) -> Counter(display, label)
    entity_counts: Counter = Counter()                              # (text, label, city)
    asp_stats: dict[str, dict[str, dict]] = defaultdict(dict)       # city -> aspect -> stats
    pair_stats: dict[str, dict[tuple, dict]] = defaultdict(dict)

    for doc, (city, field) in nlp.pipe(stream(), as_tuples=True, batch_size=batch_size, n_process=n_process):
        for tok in doc:
            if tok.is_alpha and tok.text == tok.lower_:
                lowercase_seen[tok.text] += 1
        # ---- entities
        for ent in doc.ents:
            if ent.label_ in RULER_LABELS:
                pat = lookup.get(ent.text.lower())
                display = (pat.get("canonical") if pat else None) or ent.text
                ent_counts[(city, "ruler")][(display, ent.label_)] += 1
                entity_counts[(ent.text, ent.label_, city)] += 1
            elif ent.label_ in NER_LABELS:
                name = _norm_ent_text(ent.text)
                if _ner_ok(name):
                    ent_counts[(city, "ner")][(name, ent.label_)] += 1
                    entity_counts[(name, ent.label_, city)] += 1

        # ---- sentences, aspects, pairs
        sents = list(doc.sents)
        starts = [s.start for s in sents]
        scores = [senti(s.text.strip()) for s in sents]
        seen_aspects: set[tuple[int, str]] = set()
        for chunk in doc.noun_chunks:
            a = _aspect_of(chunk)
            if a is None:
                continue
            si = bisect_right(starts, chunk.start) - 1
            if (si, a) in seen_aspects:
                continue
            seen_aspects.add((si, a))
            st = asp_stats[city].setdefault(a, {"scores": [], "neg_field": 0})
            st["scores"].append(scores[si])
            st["neg_field"] += field == "negative"
        for ti, mod, head in _pairs_in_sentence(doc):
            si = bisect_right(starts, ti) - 1
            st = pair_stats[city].setdefault((mod, head), {"scores": []})
            st["scores"].append(scores[si])

    def common_word_string(text: str) -> bool:
        return all(lowercase_seen[w.lower()] >= COMMON_WORD_MIN_LOWERCASE for w in text.split())

    for k in [k for k in ent_counts if k[1] == "ner"]:
        for key in [key for key in ent_counts[k] if common_word_string(key[0])]:
            del ent_counts[k][key]
    for key in [key for key in entity_counts if key[1] in NER_LABELS and common_word_string(key[0])]:
        del entity_counts[key]

    cities: dict[str, dict] = {}
    all_cities = sorted({r["city"] for r in reviews})
    for city in all_cities:
        def top_ents(kind, label_filter=None, n=30):
            items = [(d, l, c) for (d, l), c in ent_counts[(city, kind)].items()
                     if label_filter is None or l == label_filter]
            if kind == "ner":                                       # merge case variants
                merged: dict[tuple, list] = {}
                for d, l, c in items:
                    k = (d.lower(), l)
                    if k in merged:
                        merged[k][2] += c
                    else:
                        merged[k] = [d, l, c]
                items = [tuple(v) for v in merged.values()]
            items.sort(key=lambda x: (-x[2], x[0]))
            return [{"text": d, "label": l, "count": c} for d, l, c in items[:n]]

        aspects = []
        for a, st in asp_stats[city].items():
            n = len(st["scores"])
            if n < 5:
                continue
            aspects.append({
                "aspect": a, "count": n,
                "mean_compound": round(sum(st["scores"]) / n, 3),
                "pos_share": round(sum(s >= POS_T for s in st["scores"]) / n, 3),
                "neg_share": round(sum(s <= NEG_T for s in st["scores"]) / n, 3),
                "negative_field_share": round(st["neg_field"] / n, 3),
            })
        aspects.sort(key=lambda x: (-x["count"], x["aspect"]))
        pairs = []
        for (mod, head), st in pair_stats[city].items():
            n = len(st["scores"])
            if n < 3:
                continue
            pairs.append({"modifier": mod, "head": head, "count": n,
                          "mean_compound": round(sum(st["scores"]) / n, 3)})
        pairs.sort(key=lambda x: (-x["count"], x["modifier"], x["head"]))

        ner_items = [i for i in top_ents("ner", None, 10_000)]
        cities[city] = {
            "entities": ner_items[:30],
            "brands": top_ents("ruler", "BRAND"),
            "landmarks": top_ents("ruler", "LANDMARK"),
            "transport": top_ents("ruler", "TRANSPORT"),
            "aspects": aspects[:50],
            "aspect_pairs": pairs[:50],
        }
    return {"cities": cities, "entity_counts": dict(entity_counts)}


# --------------------------------------------------------------------------- gazetteer

def build_gazetteer_entries(entity_counts: dict, reviews: list[dict], min_ner_count: int = 3) -> list[dict]:
    """Union of ruler patterns, statistical NER GPE/LOC/FAC/ORG (count >= min) and dataset hotel names.

    Dedupe is case-insensitive with priority ruler > dataset > ner; sorted longest first, then by count.
    Every item validates against schemas/gazetteer.schema.json (items).
    """
    by_lower: dict[str, dict] = {}
    # W3c: strip leading articles from every NER/ruler text (keep-list exempt) and re-aggregate the counts.
    _norm: Counter = Counter()
    for (text, label, city), n in entity_counts.items():
        _norm[(strip_leading_article(text), label, city)] += n
    entity_counts = dict(_norm)

    def _put(entry: dict, stripped: bool) -> None:
        """Insert unless the key exists; a collision caused by stripping merges (mask False wins, same-source counts add)."""
        key = entry["text"].lower()
        old = by_lower.get(key)
        if old is None:
            by_lower[key] = entry
        elif stripped:
            old["mask"] = bool(old["mask"] and entry["mask"])
            if old["source"] == entry["source"] and entry["source"] != "ruler":   # ruler counts are per surface already
                old["count"] += entry["count"]

    # 1. ruler: every pattern, count = hits of that surface form (summed over cities)
    hits: Counter = Counter()
    pattern_keys = {(strip_leading_article(p["pattern"]).lower(), p["label"])
                    for p in load_patterns() if isinstance(p["pattern"], str)}
    for (text, label, _city), n in entity_counts.items():
        if label in RULER_LABELS or (text.lower(), label) in pattern_keys:   # incl. GPE exonym patterns
            hits[(text.lower(), label)] += n
    for p in load_patterns():
        if not isinstance(p["pattern"], str):
            continue
        text = strip_leading_article(p["pattern"])
        stripped = text != p["pattern"]
        if not (2 <= len(text) <= 80):
            continue
        key = text.lower()
        if key in by_lower and not stripped:
            continue
        e = {"text": text, "label": p["label"], "city": p.get("city"),
             "count": int(hits.get((key, p["label"]), 0)), "source": "ruler",
             "mask": bool(p.get("mask", True))}
        if p.get("canonical"):
            e["canonical"] = p["canonical"]
        if p.get("lang"):
            e["lang"] = p["lang"]
        _put(e, stripped)

    # 2. dataset hotel names
    hotel_counts: Counter = Counter()
    hotel_city: dict[str, Counter] = defaultdict(Counter)
    lowercase_seen: Counter = Counter()
    for r in reviews:
        for key in ("positive_text", "negative_text"):
            lowercase_seen.update(w for w in re.findall(r"[^\W\d_]+", r.get(key) or "") if w.islower())
        name = repair_hotel_name(r.get("hotel_name") or "")        # None = unrecoverable mojibake -> drop
        if name and 2 <= len(name) <= 80:
            hotel_counts[name] += 1
            hotel_city[name][r["city"]] += 1
    stripped_counts: Counter = Counter()                             # merge "The X" + "X" before the keep/mask decision
    stripped_city: dict[str, Counter] = defaultdict(Counter)
    for name, n in hotel_counts.items():
        text = strip_leading_article(name, only=HOTEL_STRIP_ARTICLES)    # "The Westin Palace" -> "Westin Palace"
        stripped_counts[text] += n
        stripped_city[text].update(hotel_city[name])
    for text, n in stripped_counts.items():
        key = text.lower()
        if key in by_lower:
            continue
        keep, do_mask = hotel_entry_ok(text, n, lowercase_seen)
        if not keep:
            continue
        by_lower[key] = {"text": text, "label": "HOTEL", "city": stripped_city[text].most_common(1)[0][0],
                         "count": n, "source": "dataset", "mask": do_mask}

    # 3. statistical NER
    agg: dict[tuple, Counter] = defaultdict(Counter)                # (lower, label) -> Counter(city)
    disp: dict[tuple, Counter] = defaultdict(Counter)               # surface variants
    for (text, label, city), n in entity_counts.items():
        if label not in GAZETTEER_NER_LABELS:
            continue
        agg[(text.lower(), label)][city] += n
        disp[(text.lower(), label)][text] += n
    for (key, label), cc in sorted(agg.items(), key=lambda kv: -sum(kv[1].values())):
        total = sum(cc.values())
        if total < min_ner_count or key in by_lower:
            continue
        text = disp[(key, label)].most_common(1)[0][0]
        if not _ner_ok(text):
            continue
        if label in ("ORG", "FAC") and (len(text) < NER_ORG_MIN_LEN or total < max(min_ner_count, NER_ORG_MIN_COUNT)):
            continue
        # R5 #3: statistical NER is never trusted to freeze a string (small sm models are noisy): highlight only.
        by_lower[key] = {"text": text, "label": label, "city": cc.most_common(1)[0][0], "count": total,
                         "source": "ner", "mask": False}

    entries = sorted(by_lower.values(), key=lambda e: (-len(e["text"]), -e["count"], e["text"].lower()))
    if len(entries) > 5000:                                          # schema maxItems; drop weakest ner first
        prio = {"ruler": 2, "dataset": 1, "ner": 0}
        keep = sorted(entries, key=lambda e: (-prio[e["source"]], -e["count"]))[:5000]
        entries = sorted(keep, key=lambda e: (-len(e["text"]), -e["count"], e["text"].lower()))
    return entries


# --------------------------------------------------------------------------- phrases, svg, lexicon

def phrase_info(nlp, text: str, doc=None) -> dict:
    """{"lemmas": [lowercase, no punctuation], "noun_chunks": [chunk text]} for one short phrase.

    Pass an already parsed ``doc`` to avoid parsing the same phrase twice (R5 #13)."""
    doc = doc if doc is not None else nlp(text)
    lemmas = [t.lemma_.lower() for t in doc if not (t.is_punct or t.is_space)]
    try:
        chunks = [c.text for c in doc.noun_chunks]
    except NotImplementedError:                                     # language without a syntax iterator
        chunks = []
    return {"lemmas": lemmas, "noun_chunks": chunks}


def dep_svg(nlp, text: str, doc=None) -> str:
    """Standalone dependency-parse SVG (displaCy, compact).  Contains xmlns, so it works inside <img>.

    https://spacy.io/usage/visualizers#dep  (never displacy.serve in the build)
    """
    doc = doc if doc is not None else nlp(text)
    svg = displacy.render(doc, style="dep", jupyter=False,
                          options={"compact": True, "bg": "#ffffff", "color": "#1f2933", "font": "Arial"})
    return svg.strip()


_SENT_INITIAL_CAP = re.compile(r"((?:^|[.!?\u00bf\u00a1]\s*)[\"\u00ab(]?)([A-Z\u00c0-\u00d6\u00d8-\u00de])(?=[a-z\u00e0-\u00f6\u00f8-\u00ff])")


def decapitalize_sentence_starts(text: str) -> str:
    """Lowercase the first letter of each sentence ('Andiamo' -> 'andiamo').

    Finding (spaCy 3.8.0): it/es/fr statistical (edit-tree) lemmatizers leave sentence-initial capitalised
    verbs unlemmatised ('Andiamo' -> 'Andiamo', but 'andiamo' -> 'andare').  Acronyms (NH) are untouched.
    """
    return _SENT_INITIAL_CAP.sub(lambda m: m.group(1) + m.group(2).lower(), text)


def collect_analyses(nlp, texts: Iterable[str], batch_size: int = 256) -> dict[str, Counter]:
    """surface_lower -> Counter((lemma, pos, morph)).  Skips punctuation, spaces, numbers, long forms."""
    acc: dict[str, Counter] = defaultdict(Counter)
    if nlp.lang != "en":
        texts = (decapitalize_sentence_starts(t) for t in texts)
    for doc in nlp.pipe(texts, batch_size=batch_size):
        for t in doc:
            if t.is_punct or t.is_space or t.like_num or any(c.isdigit() for c in t.text):
                continue
            surf = t.text.lower()
            if not (1 <= len(surf) <= 40) or " " in surf or not any(c.isalpha() for c in surf):
                continue
            pos = t.pos_ if t.pos_ in UPOS else "X"
            if pos == "PUNCT":
                continue
            acc[surf][(t.lemma_.lower() or surf, pos, str(t.morph))] += 1
    return acc


def best_analysis(counter: Counter) -> dict:
    (lemma, pos, morph), _ = counter.most_common(1)[0]
    return {"lemma": lemma, "pos": pos, "morph": morph}


def lexicon(nlp, texts: Iterable[str]) -> dict:
    """{surface_lower: {"lemma","pos","morph"}}; for ambiguous forms the most frequent analysis wins."""
    return {s: best_analysis(c) for s, c in collect_analyses(nlp, texts).items()}
