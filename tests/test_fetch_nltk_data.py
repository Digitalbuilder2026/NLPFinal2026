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
