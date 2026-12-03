"""NLTK code that runs INSIDE Pyodide (owner: nltk-expert / Nora). Loaded by web/src/nlp-worker.js.

Only NLTK + stdlib. Must work on Pyodide's NLTK (3.9.x) and on the build venv (3.10.x).
Data in the browser is exactly (served from our own site, written into MEMFS by the worker):
  tokenizers/punkt_tab/{english,spanish,italian,french}
  corpora/stopwords/{english,spanish,italian,french}
  sentiment/vader_lexicon.zip
No downloads here (never nltk.download()).

Docs: https://www.nltk.org/api/nltk.tokenize.html ; https://www.nltk.org/howto/sentiment.html ;
      https://pyodide.org/en/stable/usage/loading-packages.html

KEEP the tokenization/stopword logic in sync with scripts/nlp/nltk_part.py
(tests/test_nlp_runtime.py checks parity). VADER is English-only.
"""
import json
import re
import unicodedata

LANG_NAMES = {"en": "english", "es": "spanish", "it": "italian", "fr": "french"}
MAX_CHARS = 2000
DOMAIN_STOPWORDS = {"en": {"would", "could", "also", "us", "get", "got", "one", "even", "really"}}  # == nltk_part

# Romance elision split (see nltk_part.py for the rationale).
_ELISION_PREFIXES = {
    "fr": "c|d|j|l|m|n|s|t|qu|jusqu|lorsqu|puisqu|quoiqu",
    "it": "c|d|l|m|n|s|t|v|un|all|dall|dell|nell|sull|coll|quest|quell|dov|com|anch|nient|sant|bell|cos|tutt",
}
_ELISION_RE = {lang: re.compile(r"^(" + alts + r")'(?=\w)", re.IGNORECASE) for lang, alts in _ELISION_PREFIXES.items()}

# Elision note (R6 #3): "dov'e", "l'hotel" are split here at the elided prefix ("dov'" + "e"); English
# contractions follow Treebank ("can't" -> "ca", "n't"), which is fine for display and stopword flags.

# Spanish inverted marks (R6 #1): Treebank glues a leading mark to the next word ("¿Donde"), which would
# be non-alphabetic and miss stopword lookups. Split leading runs of ¿ / ¡ into their own tokens.
_INVERTED_LEAD_RE = re.compile(r"^([¿¡]+)(?=\w)")

# Punkt abbreviations per language (R6 #2), lowercase, no final period. Not added: "no", "st", "pl".
# KEEP IN SYNC with scripts/nlp/nltk_part.py. https://www.nltk.org/api/nltk.tokenize.punkt.html
_ABBREVS = {
    "en": {"mr", "mrs", "ms", "dr", "prof", "sr", "jr", "p.m", "a.m", "approx", "tel", "ave", "blvd"},
    "es": {"sr", "sra", "srta", "dr", "dra", "av", "avda", "ud", "uds", "tel", "pza", "ctra", "p.m", "a.m"},
    "it": {"sig", "sigg", "sig.ra", "dr", "dott", "prof", "avv", "ing", "tel", "p.zza", "v.le", "c.so", "p.m", "a.m"},
    "fr": {"m", "mm", "mme", "mmes", "mlle", "mlles", "dr", "pr", "me", "av", "bd", "tel", "p.m", "a.m"},
}

_sia = None
_stop = {}
_punkt_cache = {}


def setup(nltk_data_dir="/nltk_data"):
    """Register the data dir and build the VADER analyzer once. Returns a small status dict."""
    global _sia
    import nltk

    if nltk_data_dir not in nltk.data.path:
        nltk.data.path.insert(0, nltk_data_dir)
    from nltk.sentiment.vader import SentimentIntensityAnalyzer

    _sia = SentimentIntensityAnalyzer()
    for lang in LANG_NAMES:  # fail fast if data is missing
        _stopwords(lang)
        _punkt(lang)
    return {"nltk": nltk.__version__, "ready": True}


def _stopwords(lang):
    if lang not in _stop:
        from nltk.corpus import stopwords

        words = {w.lower() for w in stopwords.words(LANG_NAMES[lang])}
        _stop[lang] = words | DOMAIN_STOPWORDS.get(lang, set())
    return _stop[lang]


def _lang_name(lang):
    if lang not in LANG_NAMES:
        raise ValueError("unsupported language %r; expected one of %s" % (lang, sorted(LANG_NAMES)))
    return LANG_NAMES[lang]


def _prep(text):
    return unicodedata.normalize("NFC", text[:MAX_CHARS]).replace("’", "'").replace("ʼ", "'")


def _punkt(lang):
    tok = _punkt_cache.get(lang)
    if tok is None:
        from nltk.tokenize.punkt import PunktTokenizer  # exists in NLTK 3.9.x and 3.10.x

        tok = PunktTokenizer(LANG_NAMES[lang])
        tok._params.abbrev_types.update(_ABBREVS[lang])
        _punkt_cache[lang] = tok
    return tok


def _split_inverted(toks, lang):
    if lang != "es":
        return toks
    out = []
    for t in toks:
        m = _INVERTED_LEAD_RE.match(t)
        if m:
            out.extend(m.group(1))
            out.append(t[m.end():])
        else:
            out.append(t)
    return out


def _merge_split_apostrophes(toks, lang):
    """NLTK 3.9.4 (Pyodide) tokenizes Italian "dov'e" as dov / ' / e where 3.10.x keeps "dov'e" whole.
    Re-join [prefix, "'", rest] so both versions give identical tokens (R6 #3), then the elision split runs."""
    out = []
    i = 0
    while i < len(toks):
        if i + 2 < len(toks) and toks[i + 1] == "'" and toks[i].isalpha() and toks[i + 2][:1].isalnum():
            out.append(toks[i] + "'" + toks[i + 2])
            i += 3
        else:
            out.append(toks[i])
            i += 1
    return out


def _split_elisions(toks, lang):
    rx = _ELISION_RE.get(lang)
    if rx is None:
        return toks
    toks = _merge_split_apostrophes(toks, lang)
    out = []
    for t in toks:
        m = rx.match(t)
        if m:
            out.append(t[: m.end()])
            out.append(t[m.end():])
        else:
            out.append(t)
    return out


def vader(text):
    """English-only VADER scores {neg, neu, pos, compound}, rounded to 3."""
    if _sia is None:
        setup()
    s = _sia.polarity_scores(_prep(text or ""))  # same cut-off + NFC/apostrophe handling as analyze() (R3 #11)
    return {k: round(float(s[k]), 3) for k in ("neg", "neu", "pos", "compound")}


def analyze(text, lang):
    """-> {"lang", "sentences": [{"text", "tokens": [{"text","is_stop","is_alpha"}]}], "vader": {...} | None}"""
    from nltk.tokenize import word_tokenize

    name = _lang_name(lang)
    text = _prep(text or "")
    stop = _stopwords(lang)
    sents = []
    for s in _punkt(lang).tokenize(text):
        toks = _split_inverted(_split_elisions(word_tokenize(s, language=name, preserve_line=True), lang), lang)
        sents.append({
            "text": s,
            "tokens": [{"text": t, "is_stop": t.lower() in stop, "is_alpha": t.isalpha()} for t in toks],
        })
    return {"lang": lang, "sentences": sents, "vader": vader(text) if lang == "en" and text.strip() else None}


def analyze_json(text, lang):
    """Same as analyze() but returns a JSON string (avoids PyProxy conversion in the worker)."""
    return json.dumps(analyze(text, lang), ensure_ascii=False)


def vader_json(text):
    return json.dumps(vader(text))
