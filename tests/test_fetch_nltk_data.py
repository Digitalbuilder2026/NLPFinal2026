"""Tests for scripts/fetch_nltk_data.py output (owner: pyodide-engineer). Needs the script to have run once."""
import json
import zipfile

import pytest

from scripts import fetch_nltk_data as f

LANGS = ["english", "spanish", "italian", "french"]


@pytest.fixture(scope="module")
def built():
    if not f.ZIP_PATH.exists():
        f.download_missing()
        f.package()
    return f.ZIP_PATH


def test_zip_has_exactly_required_paths(built):
    names = set(zipfile.ZipFile(built).namelist())
    for lang in LANGS:
        assert f"corpora/stopwords/{lang}" in names
        for fn in ("abbrev_types.txt", "collocations.tab", "ortho_context.tab", "sent_starters.txt"):
            assert f"tokenizers/punkt_tab/{lang}/{fn}" in names
    assert "sentiment/vader_lexicon.zip" in names
    assert len(names) == 4 + 16 + 1  # nothing else (no other languages, no READMEs)
    assert all(n.startswith(("tokenizers/punkt_tab/", "corpora/stopwords/", "sentiment/")) for n in names)


def test_zip_is_deterministic():
    assert f.build_zip_bytes(f.collect_files()) == f.build_zip_bytes(f.collect_files())


def test_manifest_shape(built):
    m = json.loads(f.MANIFEST_PATH.read_text())
    assert set(m) == {"version", "generated_at", "files", "bytes"}
    assert m["version"] == "1.0.0" and m["generated_at"].endswith("Z")
    assert m["files"] == sorted(zipfile.ZipFile(built).namelist())
    assert m["bytes"] == built.stat().st_size < 2_000_000


def test_nltk_reads_the_zip(built, tmp_path, monkeypatch):
    """The shipped zip, unpacked like the browser does, is usable by NLTK: tokenize, stopwords, VADER for 4 languages."""
    import nltk
    from nltk.corpus import stopwords
    from nltk.data import find
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    from nltk.tokenize import sent_tokenize, word_tokenize

    zipfile.ZipFile(built).extractall(tmp_path)
    monkeypatch.setattr(nltk.data, "path", [str(tmp_path)])
    samples = {
        "english": "Where is the station? It is near the hotel.",
        "spanish": "Donde esta la estacion? Esta cerca del hotel.",
        "italian": "Dove e la stazione? E vicino all'hotel.",
        "french": "Ou est la gare? Elle est pres de l'hotel.",
    }
    for lang, text in samples.items():
        assert len(sent_tokenize(text, language=lang)) == 2, lang
        assert len(word_tokenize(text, language=lang)) > 5, lang
        sw = stopwords.words(lang)  # reads the plain-text file from the unpacked tree
        assert len(sw) > 50, lang
    # the lexicon zip must resolve from the unpacked tree (not from the real cache)
    assert str(tmp_path) in str(find("sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt"))
    assert SentimentIntensityAnalyzer().polarity_scores("The hotel was wonderful!")["compound"] > 0.05


def test_nltk_data_env_takes_first_entry(monkeypatch):
    import importlib
    import os

    monkeypatch.setenv("NLTK_DATA", os.pathsep.join(["/tmp/a_first", "/tmp/b_second"]))
    try:
        assert importlib.reload(f).NLTK_DIR.as_posix() == "/tmp/a_first"
    finally:
        monkeypatch.undo()
        importlib.reload(f)
