"""Tests for web/src/py/nlp_runtime.py (the code that runs in Pyodide) and parity with nltk_part."""
import importlib.util
import os

import pytest

from scripts.common import ROOT, ensure_nltk_path

ensure_nltk_path()


@pytest.fixture(scope="module")
def rt():
    spec = importlib.util.spec_from_file_location("nlp_runtime", ROOT / "web/src/py/nlp_runtime.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.setup(os.environ["NLTK_DATA"])
    return mod


def test_english_has_vader_and_sentences(rt):
    r = rt.analyze("Where is the train station? I love it.", "en")
    assert [s["text"] for s in r["sentences"]] == ["Where is the train station?", "I love it."]
    assert r["vader"]["compound"] > 0
    toks = {t["text"]: t for t in r["sentences"][0]["tokens"]}
    assert toks["Where"]["is_stop"] and not toks["station"]["is_stop"] and not toks["?"]["is_alpha"]


@pytest.mark.parametrize("lang,text,n_sent", [
    ("es", "¿Dónde está la estación? Me gusta el hotel.", 2),
    ("it", "Dov'è la stazione? Vorrei una camera.", 2),
    ("fr", "Où est l'hôtel ? Je voudrais une chambre.", 2),
])
def test_romance_languages_no_vader(rt, lang, text, n_sent):
    r = rt.analyze(text, lang)
    assert r["vader"] is None and len(r["sentences"]) == n_sent
    assert all(isinstance(t["is_stop"], bool) for s in r["sentences"] for t in s["tokens"])


def test_truncation_and_errors(rt):
    r = rt.analyze("Good. " * 1000, "en")
    assert sum(len(s["text"]) for s in r["sentences"]) <= 2000
    with pytest.raises(ValueError):
        rt.analyze("hallo", "de")
    assert rt.analyze("", "en")["vader"] is None


def test_parity_with_build_side(rt):
    from scripts.nlp import nltk_part as n

    cases = [("en", "I don't like the 3.5 km walk. It's fine."), ("fr", "Où est l'hôtel, s'il vous plaît ?"),
             ("it", "Dov’è l'albergo dell'aeroporto?"), ("es", "¿Cuánto cuesta una habitación?")]
    for lang, text in cases:
        got = [t["text"] for s in rt.analyze(text, lang)["sentences"] for t in s["tokens"]]
        assert got == n.tokens(text, lang)
    assert rt.vader("Terrible, dirty room!")["compound"] == n.vader("Terrible, dirty room!")["compound"]
    assert rt.analyze_json("Hi.", "en").startswith("{")
