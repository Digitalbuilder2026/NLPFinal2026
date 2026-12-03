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

LANG_NAMES = {"en": "english", "es": "spanish", "it": "italian", "fr": "french"}
MAX_CHARS = 2000
DOMAIN_STOPWORDS = {"en": {"would", "could", "also", "us", "get", "got", "one", "even", "really"}}

# Romance elision split (see nltk_part.py for the rationale).
_ELISION_PREFIXES = {
    "fr": "c|d|j|l|m|n|s|t|qu|jusqu|lorsqu|puisqu|quoiqu",
    "it": "c|d|l|m|n|s|t|v|un|all|dall|dell|nell|sull|coll|quest|quell|dov|com|anch|nient|sant|bell|cos|tutt",
}
_ELISION_RE = {lang: re.compile(r"^(" + alts + r")'(?=\w)", re.IGNORECASE) for lang, alts in _ELISION_PREFIXES.items()}

_sia = None
_stop = {}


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
        nltk.tokenize.sent_tokenize("Test.", language=LANG_NAMES[lang])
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
    return text[:MAX_CHARS].replace("’", "'").replace("ʼ", "'")


def _split_elisions(toks, lang):
    rx = _ELISION_RE.get(lang)
    if rx is None:
        return toks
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
    s = _sia.polarity_scores(text[:MAX_CHARS])
    return {k: round(float(s[k]), 3) for k in ("neg", "neu", "pos", "compound")}


def analyze(text, lang):
    """-> {"lang", "sentences": [{"text", "tokens": [{"text","is_stop","is_alpha"}]}], "vader": {...} | None}"""
    from nltk.tokenize import sent_tokenize, word_tokenize

    name = _lang_name(lang)
    text = _prep(text or "")
    stop = _stopwords(lang)
    sents = []
    for s in sent_tokenize(text, language=name):
        toks = _split_elisions(word_tokenize(s, language=name, preserve_line=True), lang)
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
