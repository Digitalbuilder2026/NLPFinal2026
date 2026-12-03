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


# ---- R6 #1 / #2: inverted marks, Punkt abbreviations ------------------------------------------
def test_spanish_inverted_marks_split_and_alpha(rt):
    toks = [t for s in rt.analyze("¿Dónde está la estación? ¡Gracias!", "es")["sentences"] for t in s["tokens"]]
    texts = [t["text"] for t in toks]
    assert texts[:2] == ["¿", "Dónde"] and "¡" in texts and "¿Dónde" not in texts
    assert next(t for t in toks if t["text"] == "Dónde")["is_alpha"]
    assert next(t for t in toks if t["text"] == "la")["is_stop"]


@pytest.mark.parametrize("lang,text,n_sent", [
    ("fr", "Mme. Dupont est à l'hôtel. M. Martin aussi.", 2),
    ("it", "Il Sig. Rossi è arrivato. Dov'è la stazione?", 2),
    ("es", "El Sr. García llegó. La Sra. López no.", 2),
    ("en", "Mr. Smith arrived at 5 p.m. We left.", 1),
])
def test_abbreviations_do_not_split_sentences(rt, lang, text, n_sent):
    sents = [s["text"] for s in rt.analyze(text, lang)["sentences"]]
    assert len(sents) == n_sent, sents


# Shared with the build side: expected token streams are fixed here so ANY NLTK version must reproduce them.
PARITY_CASES = [
    ("en", "I don't like the 3.5 km walk. It's fine."), ("en", "Mr. Smith left at 5 p.m. We stayed."),
    ("en", "No kettle in the room!!! The AC didn't work."), ("en", "Can't complain; great location, 10/10."),
    ("en", "Where is the train station? Thanks."), ("en", "Dr. Lee said no. Fine."),
    ("fr", "Où est l'hôtel, s'il vous plaît ?"), ("fr", "Mme. Dupont et M. Martin sont là. J'ai faim."),
    ("fr", "Qu'est-ce que c'est ? Aujourd'hui, c'est lundi."), ("fr", "Je voudrais une chambre pour deux nuits."),
    ("fr", "L’hôtel est près de l’aéroport."),
    ("it", "Dov’è l'albergo dell'aeroporto?"), ("it", "Il Sig. Rossi è qui. Vorrei un'altra camera."),
    ("it", "Quant'è? Sull'autobus c'è posto."), ("it", "Buongiorno, dov'è la fermata dell'autobus?"),
    ("es", "¿Cuánto cuesta una habitación?"), ("es", "El Sr. García llegó. ¡Qué bien! ¿Y la Sra. López?"),
    ("es", "¿Dónde está el baño? Necesito ayuda, por favor."), ("es", "Hola,¿qué tal? Son las 5 p.m. Gracias."),
    ("es", "Café con leche, por favor."),
]


def test_parity_with_build_side_extended(rt):
    from scripts.nlp import nltk_part as n

    for lang, text in PARITY_CASES:
        got_s = [s["text"] for s in rt.analyze(text, lang)["sentences"]]
        assert got_s == n.sentences(text, lang), (lang, text)
        got = [t["text"] for s in rt.analyze(text, lang)["sentences"] for t in s["tokens"]]
        assert got == n.tokens(text, lang), (lang, text)


def test_parity_nltk_394_vs_current(rt, tmp_path):
    """R6 #10: Pyodide ships NLTK 3.9.4, the build venv has 3.10.x. Run the runtime in a subprocess against
    the vendored 3.9.4 wheel and require identical output (sentences, tokens, stop/alpha flags, VADER)."""
    import json
    import subprocess
    import sys
    import zipfile

    wheel = ROOT / "web/public/pyodide/nltk-3.9.4-py3-none-any.whl"
    if not wheel.exists():
        pytest.skip("nltk 3.9.4 wheel not fetched (scripts/fetch_pyodide.py)")
    zipfile.ZipFile(wheel).extractall(tmp_path / "n394")
    script = (
        "import sys, json, importlib.util\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import nltk\n"
        "spec = importlib.util.spec_from_file_location('rt', sys.argv[2]); m = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(m); m.setup(sys.argv[3])\n"
        "cases = json.loads(sys.argv[4])\n"
        "print(json.dumps({'v': nltk.__version__, 'out': [m.analyze(t, l) for l, t in cases]}))\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path / "n394"), str(ROOT / "web/src/py/nlp_runtime.py"),
         os.environ["NLTK_DATA"], json.dumps(PARITY_CASES)],
        capture_output=True, text=True, check=True, cwd=tmp_path,
    )
    old = json.loads(res.stdout)
    assert old["v"].startswith("3.9"), old["v"]
    assert old["out"] == [rt.analyze(t, l) for l, t in PARITY_CASES]


def test_vader_direct_matches_analyze_prep(rt):
    t = "I don’t like it. " + "Good. " * 1000
    assert rt.vader(t) == rt.analyze(t, "en")["vader"]
    assert rt.vader("It wasn’t good")["compound"] < 0
