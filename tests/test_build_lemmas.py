"""Tests for scripts/build_lemmas.py (owner: spacy-expert)."""
import json
import shutil
from pathlib import Path

from scripts import build_lemmas
from scripts.common import validate

ROOT = Path(__file__).resolve().parent.parent


def test_build_lemmas_from_example_phrasebook(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(ROOT / "schemas/examples/phrasebook.example.json", data / "phrasebook.json")
    build = tmp_path / "build"
    build.mkdir()
    rc = build_lemmas.main(["--out", str(data), "--build-dir", str(build),
                            "--pairs", str(tmp_path / "none.json")])
    assert rc == 0
    for lang in ("en", "es", "it", "fr"):
        doc = json.loads((data / f"lemmas_{lang}.json").read_text(encoding="utf-8"))
        validate(doc, "lemmas")
        assert doc["lang"] == lang and doc["stats"]["n_entries"] == len(doc["entries"]) > 0
        assert sum(doc["stats"]["sources"].values()) == doc["stats"]["n_entries"]
    en = json.loads((data / "lemmas_en.json").read_text())["entries"]
    assert en["is"]["lemma"] == "be"
    # second run is a no-op (stamp matches)
    before = (data / "lemmas_en.json").stat().st_mtime_ns
    build_lemmas.main(["--out", str(data), "--build-dir", str(build), "--pairs", str(tmp_path / "none.json")])
    assert (data / "lemmas_en.json").stat().st_mtime_ns == before


def test_walk_strings_tolerates_shapes():
    obj = {"pairs": [{"en": "a b", "es": "c"}, {"EN": "d"}], "meta": {"x": 1}}
    assert list(build_lemmas._walk_strings(obj, "en")) == ["a b", "d"]
