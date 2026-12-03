"""NLTK part of the build (owner: nltk-expert / Nora).

Pure functions: no file writes, no downloads. NLTK data (punkt_tab, stopwords,
vader_lexicon) must already be in NLTK_DATA (scripts.common sets it to .cache/nltk_data).
Interface fixed by docs/08-build-plan.md section 2.1.

Official docs relied on:
- Tokenizers:    https://www.nltk.org/api/nltk.tokenize.html
- Stopwords:     https://www.nltk.org/book/ch02.html (section 4.1 Wordlist Corpora)
- FreqDist:      https://www.nltk.org/api/nltk.probability.html
- Collocations:  https://www.nltk.org/howto/collocations.html
- VADER:         https://www.nltk.org/howto/sentiment.html
                 https://github.com/cjhutto/vaderSentiment (thresholds +-0.05)
- BLEU / chrF:   https://www.nltk.org/api/nltk.translate.bleu_score.html
                 https://www.nltk.org/api/nltk.translate.chrf_score.html

Language assumptions (stated once, used everywhere): sentence/word tokenizers and stopword
lists are chosen per language with ``LANG_NAMES``; VADER is ENGLISH-ONLY and is only ever
applied to English text.
"""
from __future__ import annotations

import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache

from scripts.common import ensure_nltk_path

ensure_nltk_path()

from nltk.collocations import (  # noqa: E402
    BigramAssocMeasures,
    BigramCollocationFinder,
    TrigramAssocMeasures,
    TrigramCollocationFinder,
)
from nltk.corpus import stopwords as _stopwords  # noqa: E402
from nltk.probability import FreqDist  # noqa: E402
from nltk.sentiment.vader import SentimentIntensityAnalyzer  # noqa: E402
from nltk.tokenize import word_tokenize  # noqa: E402
from nltk.tokenize.punkt import PunktTokenizer  # noqa: E402
from nltk.translate.bleu_score import SmoothingFunction, corpus_bleu  # noqa: E402
from nltk.translate.chrf_score import corpus_chrf  # noqa: E402

VADER_POS = 0.05
VADER_NEG = -0.05
LANG_NAMES = {"en": "english", "es": "spanish", "it": "italian", "fr": "french"}

# Domain stoplist (English reviews only), on top of NLTK's list. These are filler words that
# dominate hotel reviews without carrying a topic. We deliberately KEEP "staff", "room",
# "breakfast", "hotel", "location", ... -- they are the point of the analysis.
# NOTE (R2 #8): statistics are counted AFTER stopword removal, so a "bigram" such as "room clean" is
# two adjacent *content* words ("room was clean"), not two adjacent surface words. Counts are over
# normalized tokens, never over the raw text.
DOMAIN_STOPWORDS = {
    "en": frozenset({"would", "could", "also", "us", "get", "got", "one", "even", "really"}),
    "es": frozenset(),
    "it": frozenset(),
    "fr": frozenset(),
}

MAX_LIST = 50  # schemas/insights.schema.json: maxItems for every list

# --- Romance elision ---------------------------------------------------------------------
# Treebank/Punkt keep "l'hotel", "dell'albergo", "dov'e" as ONE token (verified on NLTK 3.10.4),
# which would make "l'hotel" and "hotel" different words in FreqDist and stopword filtering.
# We therefore split a known elided clitic prefix off the word and keep it as its own token
# ("l'", "dell'"): the prefix is not alphabetic (so it drops out of statistics), the rest is.
# Spanish has no elision. Docs: https://www.nltk.org/api/nltk.tokenize.html
# KEEP IN SYNC with web/src/py/nlp_runtime.py (tests/test_nlp_runtime.py checks parity).
_ELISION_PREFIXES = {
    "fr": "c|d|j|l|m|n|s|t|qu|jusqu|lorsqu|puisqu|quoiqu",
    "it": "c|d|l|m|n|s|t|v|un|all|dall|dell|nell|sull|coll|quest|quell|dov|com|anch|nient|sant|bell|cos|tutt",
}
_ELISION_RE = {
    lang: re.compile(rf"^({alts})'(?=\w)", re.IGNORECASE) for lang, alts in _ELISION_PREFIXES.items()
}


# Elision/contraction notes (R6 #3): Treebank leaves "dov'e" and "l'hotel" whole (handled by the split
# above) but splits English contractions ("can't" -> "ca", "n't"; "didn't" -> "did", "n't"); the
# stopword list drops "did" but keeps "n't" out of statistics because it is not alphabetic. Use
# ``normalize_keep_neg`` when negation matters (praise/complaint mining).

# --- Spanish inverted marks (R6 #1) -------------------------------------------------------
# Treebank glues a leading inverted mark to the next word ("¿Donde" is ONE non-alphabetic token),
# so stopword and lemma lookup would miss it. Split leading and trailing runs of ¿ / ¡ off tokens.
_INVERTED = "¿¡"
_INVERTED_LEAD_RE = re.compile(r"^([¿¡]+)(?=\w)")


def _split_inverted(toks: list[str], lang: str) -> list[str]:
    if lang != "es":
        return toks
    out: list[str] = []
    for t in toks:
        m = _INVERTED_LEAD_RE.match(t)
        if m:
            out.extend(m.group(1))  # one token per mark
            out.append(t[m.end():])
        else:
            out.append(t)
    return out


# --- Punkt abbreviations per language (R6 #2) ----------------------------------------------
# Punkt splits after "Mme.", "Sr.", "Sig." ... when they are missing from the trained abbreviation
# list, cutting names across MT calls. We add lowercase types WITHOUT the final period. Deliberately
# NOT added: "no", "st", "pl" (they end real sentences: "I said no."). Docs:
# https://www.nltk.org/api/nltk.tokenize.punkt.html (PunktParameters.abbrev_types)
# KEEP IN SYNC with web/src/py/nlp_runtime.py.
_ABBREVS = {
    "en": {"mr", "mrs", "ms", "dr", "prof", "sr", "jr", "p.m", "a.m", "approx", "tel", "ave", "blvd"},
    "es": {"sr", "sra", "srta", "dr", "dra", "av", "avda", "ud", "uds", "tel", "pza", "ctra", "p.m", "a.m"},
    "it": {"sig", "sigg", "sig.ra", "dr", "dott", "prof", "avv", "ing", "tel", "p.zza", "v.le", "c.so", "p.m", "a.m"},
    "fr": {"m", "mm", "mme", "mmes", "mlle", "mlles", "dr", "pr", "me", "av", "bd", "tel", "p.m", "a.m"},
}
_PUNKT: dict[str, PunktTokenizer] = {}


def _punkt(lang: str) -> PunktTokenizer:
    tok = _PUNKT.get(lang)
    if tok is None:
        tok = PunktTokenizer(_lang_name(lang))  # own instance: never mutate NLTK's shared cache
        tok._params.abbrev_types.update(_ABBREVS[lang])
        _PUNKT[lang] = tok
    return tok


def _norm_apostrophes(text: str) -> str:
    """NFC-normalize (R2 #4; e + combining accent -> e-acute) and unify curly apostrophes."""
    return unicodedata.normalize("NFC", text).replace("’", "'").replace("ʼ", "'")


# Contraction guard (R2 #2): some cleaned corpora lost the apostrophe ("didn t work well"), which VADER
# reads as positive. Restore the n't form. The data cleaner restores them too; this is a safety net.
_NT_RE = re.compile(r"\b(\w+n) t\b", re.IGNORECASE)


def fix_contractions(text: str) -> str:
    return _NT_RE.sub(r"\1't", text)


def _lang_name(lang: str) -> str:
    try:
        return LANG_NAMES[lang]
    except KeyError:
        raise ValueError(f"unsupported language {lang!r}; expected one of {sorted(LANG_NAMES)}") from None


def _merge_split_apostrophes(toks: list[str], lang: str) -> list[str]:
    """NLTK 3.9.4 (Pyodide) tokenizes Italian "dov'e" as dov / ' / e where 3.10.x keeps "dov'e" whole.
    Re-join [prefix, "'", rest] so both versions give identical tokens (R6 #3), then the elision split runs."""
    out: list[str] = []
    i = 0
    while i < len(toks):
        if i + 2 < len(toks) and toks[i + 1] == "'" and toks[i].isalpha() and toks[i + 2][:1].isalnum():
            out.append(toks[i] + "'" + toks[i + 2])
            i += 3
        else:
            out.append(toks[i])
            i += 1
    return out


def _split_elisions(toks: list[str], lang: str) -> list[str]:
    rx = _ELISION_RE.get(lang)
    if rx is None:
        return toks
    toks = _merge_split_apostrophes(toks, lang)
    out: list[str] = []
    for t in toks:
        m = rx.match(t)
        if m:
            out.append(t[: m.end()])
            out.append(t[m.end():])
        else:
            out.append(t)
    return out


def sentences(text: str, lang: str = "en") -> list[str]:
    """Punkt sentence split (punkt_tab) with the right language model."""
    return _punkt(lang).tokenize(_norm_apostrophes(text))


def _word_tokens(sentence: str, lang: str) -> list[str]:
    """Word-tokenize ONE sentence (preserve_line=True: no second Punkt pass)."""
    toks = word_tokenize(_norm_apostrophes(sentence), language=_lang_name(lang), preserve_line=True)
    return _split_inverted(_split_elisions(toks, lang), lang)


def tokens(text: str, lang: str = "en") -> list[str]:
    """Sentence-split then Treebank word-tokenize, plus Romance elision splitting."""
    out: list[str] = []
    for s in sentences(text, lang):
        out.extend(_word_tokens(s, lang))
    return out


@lru_cache(maxsize=None)
def _stopword_set(lang: str) -> frozenset[str]:
    base = {w.lower() for w in _stopwords.words(_lang_name(lang))}
    return frozenset(base | DOMAIN_STOPWORDS[lang])


def is_stopword(tok: str, lang: str = "en") -> bool:
    return tok.lower() in _stopword_set(lang)


def normalize(toks: list[str], lang: str = "en") -> list[str]:
    """For STATISTICS only (never before MT or parsing): lowercase, alphabetic, len >= 2, no stopword."""
    sw = _stopword_set(lang)
    out = []
    for t in toks:
        t = t.lower()
        if t.isalpha() and len(t) >= 2 and t not in sw:
            out.append(t)
    return out


_NEG_STEMS = frozenset({"didn", "doesn", "don", "isn", "wasn", "weren", "aren", "hasn", "haven", "hadn", "couldn",
                        "wouldn", "shouldn", "won", "mustn", "needn", "mightn", "shan", "ain", "n't", "cannot"})
_NEGATORS = frozenset({"no", "not", "never", "without"})


def normalize_keep_neg(toks: list[str], lang: str = "en") -> list[str]:
    """Like ``normalize`` but KEEPS negation (English): no / not / never / without, and n't / didn (stripped
    form) -> "not". Repeated negators collapse. For praise/complaint phrase mining only: plain
    ``normalize`` drops "no"/"not"/"didn" as stopwords, turning "no kettle" into "kettle" (R2 #1)."""
    if lang != "en":
        return normalize(toks, lang)
    sw = _stopword_set(lang)
    out: list[str] = []
    for t in toks:
        t = t.lower()
        if t in _NEG_STEMS:
            t = "not"
        if t in _NEGATORS:
            if not out or out[-1] != t:
                out.append(t)
        elif t.isalpha() and len(t) >= 2 and t not in sw:
            out.append(t)
    return out


# --- VADER (English only) ---------------------------------------------------------------
_SIA: SentimentIntensityAnalyzer | None = None


def _sia() -> SentimentIntensityAnalyzer:
    global _SIA
    if _SIA is None:
        _SIA = SentimentIntensityAnalyzer()
    return _SIA


@lru_cache(maxsize=300_000)
def _compound(text: str) -> float:
    return _sia().polarity_scores(text)["compound"]


def vader(text: str) -> dict:
    s = _sia().polarity_scores(text)
    return {k: round(float(s[k]), 3) for k in ("neg", "neu", "pos", "compound")}


def vader_label(compound: float) -> str:
    if compound >= VADER_POS:
        return "pos"
    if compound <= VADER_NEG:
        return "neg"
    return "neu"


# --- per-review analysis (cached) ---------------------------------------------------------
@lru_cache(maxsize=60_000)
def _field_sentences(text: str) -> tuple:
    """-> tuple of (n_alpha_tokens, normalized_tokens, compound, negation_keeping_tokens) per English
    sentence. The text is contraction-repaired first (``fix_contractions``) so VADER sees "didn't"."""
    out = []
    for s in sentences(fix_contractions(text), "en"):
        raw = _word_tokens(s, "en")
        n_alpha = sum(1 for t in raw if t.isalpha())
        out.append((n_alpha, tuple(normalize(raw, "en")), _compound(s), tuple(normalize_keep_neg(raw, "en"))))
    return tuple(out)


def _iter_sentences(reviews: list[dict]):
    """Yield (field, n_alpha, norm_tokens, compound, neg_tokens) over every sentence of both fields."""
    for r in reviews:
        for field, key in (("pos", "positive_text"), ("neg", "negative_text")):
            text = r.get(key) or ""
            if text:
                for n_alpha, norm, comp, negt in _field_sentences(text):
                    yield field, n_alpha, norm, comp, negt


def _ngrams(norm: tuple, n: int):
    return zip(*(norm[i:] for i in range(n)))


def _terms(counter: Counter, top_n: int) -> list[dict]:
    top_n = min(top_n, MAX_LIST)
    ranked = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    return [{"term": t, "count": int(c)} for t, c in ranked]


def _finder_phrases(docs: list[tuple], min_freq: int, top_bi: int, top_tri: int, tri_min_freq: int = 5) -> list[dict]:
    """Collocations over sentence-level documents (n-grams never cross sentences).

    Bigrams ranked by likelihood_ratio, trigrams by pmi (frequency filter first, min 5: PMI over-rewards
    rare n-grams, and freq 3 surfaced one-off review phrases). from_documents pads each document with None, so n-grams containing None are dropped.
    Docs: https://www.nltk.org/howto/collocations.html
    """
    items: list[dict] = []
    docs = [d for d in docs if len(d) >= 2]
    if not docs:
        return items
    bm, tm = BigramAssocMeasures, TrigramAssocMeasures
    bf = BigramCollocationFinder.from_documents(docs)
    bf.apply_ngram_filter(lambda *w: None in w)
    bf.apply_freq_filter(min_freq)
    for ng, score in bf.score_ngrams(bm.likelihood_ratio)[:top_bi]:
        items.append({"term": " ".join(ng), "count": int(bf.ngram_fd[ng]), "score": round(float(score), 1),
                      "measure": "likelihood_ratio", "n": 2})
    if top_tri > 0:
        tf = TrigramCollocationFinder.from_documents(docs)
        tf.apply_ngram_filter(lambda *w: None in w)
        tf.apply_freq_filter(tri_min_freq)
        for ng, score in tf.score_ngrams(tm.pmi)[:top_tri]:
            items.append({"term": " ".join(ng), "count": int(tf.ngram_fd[ng]), "score": round(float(score), 1),
                          "measure": "pmi", "n": 3})
    return items


def _sentiment_phrases(sents: list, cls: str) -> list[dict]:
    """n-grams from sentences of class `cls` ('pos' compound >= 0.05 / 'neg' <= -0.05).

    Keeps an n-gram only if it is at least as frequent in its own class as in the opposite class
    (so "front desk" does not show up as both praise and complaint). 35 bigrams + 15 trigrams, min count 3.
    Uses the negation-keeping token sequence (R2 #1) so "no kettle" / "not clean" survive; n-grams that
    end in a negator or consist only of negators are skipped.
    """
    own: dict[str, list[float]] = defaultdict(list)
    other: Counter = Counter()
    for _f, _n, _norm, comp, norm in sents:
        label = vader_label(comp)
        if label == "neu":
            continue
        for n in (2, 3):
            for ng in _ngrams(norm, n):
                if ng[-1] in _NEGATORS or all(w in _NEGATORS for w in ng):
                    continue
                term = " ".join(ng)
                if label == cls:
                    own[term].append(comp)
                else:
                    other[term] += 1
    cand = [(t, len(v), sum(v) / len(v)) for t, v in own.items() if len(v) >= 3 and len(v) >= other[t]]
    out: list[dict] = []
    for n, cap in ((2, 35), (3, 15)):
        sel = sorted((c for c in cand if c[0].count(" ") == n - 1), key=lambda c: (-c[1], c[0]))[:cap]
        out.extend({"term": t, "count": int(c), "mean_compound": round(max(-1.0, min(1.0, m)), 3)} for t, c, m in sel)
    out.sort(key=lambda d: (-d["count"], d["term"]))
    return out[:MAX_LIST]


# --- public: city blocks ------------------------------------------------------------------
def city_nltk_block(reviews: list[dict], top_n: int = 30) -> dict:
    """== insights.cities[c].nltk. Counts are over normalized (lowercase, alphabetic, non-stopword)
    tokens; n-grams are formed inside a sentence on the stopword-free token sequence (so a "bigram"
    is two adjacent CONTENT words). ``n_tokens`` = number of alphabetic word tokens before stopword removal.
    ``pos_phrases``/``neg_phrases`` use the negation-keeping sequence. Review fields are the sentence
    unit only where the corpus has no sentence punctuation (see city_vader_block).
    """
    sents = list(_iter_sentences(reviews))
    n_tokens = sum(s[1] for s in sents)
    words = FreqDist(w for _f, _n, norm, _c, _g in sents for w in norm)
    bigr: Counter = Counter()
    trigr: Counter = Counter()
    for _f, _n, norm, _c, _g in sents:
        bigr.update(" ".join(g) for g in _ngrams(norm, 2))
        trigr.update(" ".join(g) for g in _ngrams(norm, 3))
    docs = [norm for _f, _n, norm, _c, _g in sents]
    return {
        "n_tokens": int(n_tokens),
        "top_words": [{"term": t, "count": int(c)} for t, c in sorted(words.items(), key=lambda kv: (-kv[1], kv[0]))[: min(top_n, MAX_LIST)]],
        "top_bigrams": _terms(bigr, top_n),
        "top_trigrams": _terms(trigr, top_n),
        "key_phrases": _finder_phrases(docs, min_freq=5, top_bi=30, top_tri=20),
        "pos_phrases": _sentiment_phrases(sents, "pos"),
        "neg_phrases": _sentiment_phrases(sents, "neg"),
    }


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    try:
        r = statistics.correlation(xs, ys)
    except statistics.StatisticsError:  # constant input
        return None
    return round(max(-1.0, min(1.0, r)), 3)


def city_vader_block(reviews: list[dict]) -> dict:
    """== insights.cities[c].vader. VADER over the sentences of both fields (English text).

    Note (R2 #3): on this corpus a review field is usually ONE unpunctuated run, so "sentence" is
    in practice "field"; n_sentences counts Punkt sentences, which equals the field count there.
    """
    sents = list(_iter_sentences(reviews))
    comps = [s[3] for s in sents]
    counts = Counter(vader_label(c) for c in comps)
    by_field = {"pos": [], "neg": []}
    for s in sents:
        by_field[s[0]].append(s[3])

    def mean(v: list[float]) -> float:
        return round(sum(v) / len(v), 3) if v else 0.0

    xs, ys = [], []
    for r in reviews:
        text = fix_contractions(((r.get("positive_text") or "") + " " + (r.get("negative_text") or "")).strip())
        if text and r.get("reviewer_score") is not None:
            xs.append(_compound(text))
            ys.append(float(r["reviewer_score"]))
    return {
        "n_sentences": len(comps),
        "mean_compound": mean(comps),
        "label_counts": {k: int(counts.get(k, 0)) for k in ("pos", "neu", "neg")},
        "mean_compound_positive_field": mean(by_field["pos"]),
        "mean_compound_negative_field": mean(by_field["neg"]),
        "score_correlation": _pearson(xs, ys),
    }


def mine_collocations(reviews: list[dict], top_n: int = 200, min_freq: int = 5) -> list[dict]:
    """Key phrases over ALL given reviews: up to top_n bigrams (likelihood ratio) and top_n trigrams
    (PMI, freq >= 5). Items: {term, count, score, measure, n}. Used to confirm phrasebook seeds."""
    docs = [s[2] for s in _iter_sentences(reviews)]
    return _finder_phrases(docs, min_freq=min_freq, top_bi=top_n, top_tri=top_n)


# --- MT metrics ---------------------------------------------------------------------------
def _bleu_tokens(text: str, lang: str) -> list[str]:
    """NFC + lowercase + project tokenizer (which also splits Spanish inverted marks)."""
    return [t.lower() for t in tokens(unicodedata.normalize("NFC", text), lang)]


def corpus_bleu_score(hyps: list[str], refs: list[str] | list[list[str]], lang: str) -> float:
    """Corpus BLEU (0-100, 1 dp). ``lang`` is the TARGET language (tokenizer for hyps and refs).

    - refs[i] is a string, or a list of strings (several references for hypothesis i).
    - Same tokenizer (project ``tokens``: Punkt + Treebank + Romance elision split) and lowercasing for both sides.
    - Pooled n-gram counts (not the mean of sentence BLEU). Smoothing: SmoothingFunction.method1
      (adds a tiny epsilon only when an n-gram order has zero matches), so small test sets give a
      finite score; with enough matches it equals unsmoothed BLEU.
    Docs: https://www.nltk.org/api/nltk.translate.bleu_score.html
    """
    if not hyps:
        return 0.0
    ref_lists = [[r] if isinstance(r, str) else list(r) for r in refs]
    if len(ref_lists) != len(hyps):
        raise ValueError("hyps and refs must have the same length")
    h = [_bleu_tokens(x, lang) for x in hyps]
    r = [[_bleu_tokens(x, lang) for x in rs] for rs in ref_lists]
    score = corpus_bleu(r, h, smoothing_function=SmoothingFunction().method1)
    return round(100.0 * float(score), 1)


def corpus_chrf_score(hyps: list[str], refs: list[str], lang: str) -> float:
    """Corpus chrF (0-100, 1 dp): character n-grams 1-6, beta=3, whitespace ignored. Both sides are
    NFC-normalized and lowercased (same case policy as BLEU), so the score is case-insensitive.

    Caveat (R2 #5): NLTK's ``corpus_chrf`` macro-AVERAGES per-sentence F-scores over sentences and n-gram
    orders; it does not pool n-gram statistics like sacreBLEU's chrF, so values are not comparable with
    published chrF numbers. It supports ONE reference per hypothesis (a list of several uses the first).
    ``lang`` is accepted for API symmetry only.
    Docs: https://www.nltk.org/api/nltk.translate.chrf_score.html
    """
    if not hyps:
        return 0.0
    def prep(x: str) -> str:
        return unicodedata.normalize("NFC", x).lower()

    refs1 = [prep(r if isinstance(r, str) else r[0]) for r in refs]
    return round(100.0 * float(corpus_chrf(refs1, [prep(h) for h in hyps])), 1)
