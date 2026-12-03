"""Tests for scripts/build_nlp.py (owner: data-engineer). Uses the 12-review example sample; needs spaCy en model."""
import json
import shutil
from pathlib import Path


from scripts import build_nlp
from scripts.common import validate

ROOT = Path(__file__).resolve().parent.parent


def test_confirm_seed_prefers_exact_then_count():
    colls = [{"term": "air conditioning unit", "count": 50}, {"term": "air conditioning", "count": 10}]
    assert build_nlp.confirm_seed(["air conditioning"], colls)["term"] == "air conditioning"
    assert build_nlp.confirm_seed(["metro station"], colls) is None


def test_ner_entries_limits_and_skips():
    cities = {"Paris": {"spacy": {"landmarks": [{"text": "Louvre", "label": "LANDMARK", "count": 9},
                                                  {"text": "Eiffel Tower", "label": "LANDMARK", "count": 8},
                                                  {"text": "Montmartre", "label": "LANDMARK", "count": 7}],
                                  "transport": [{"text": "Gare de Lyon", "label": "TRANSPORT", "count": 5},
                                                {"text": "Metro", "label": "TRANSPORT", "count": 4}]}}}
    out = build_nlp.ner_entries(cities, [], {"metro": False})
    assert [e["source"] for e in out] == ["ner:Louvre", "ner:Eiffel Tower", "ner:Gare de Lyon"]
    assert all(e["evidence"]["city"] == "Paris" for e in out)


def test_main_on_example_sample(tmp_path):
    sample = tmp_path / "sample.json"
    shutil.copy(ROOT / "schemas/examples/sample.example.json", sample)
    out, bd = tmp_path / "data", tmp_path / "build"
    args = ["--sample", str(sample), "--out", str(out), "--build-dir", str(bd), "--stamp", str(tmp_path / "stamp")]
    assert build_nlp.main(args) == 0
    validate(json.loads((out / "insights.json").read_text(encoding="utf-8")), "insights")
    validate(json.loads((out / "gazetteer.json").read_text(encoding="utf-8")), "gazetteer")
    base = json.loads((bd / "phrasebook_base.json").read_text(encoding="utf-8"))
    assert len(base["entries"]) >= 1
    assert all((out / e["svg"]).exists() for e in base["entries"])
    assert all(e["source"] == "curated" or e["source"].startswith(("collocation:", "ner:")) for e in base["entries"])
    # second run is a no-op
    mt = (out / "insights.json").stat().st_mtime_ns
    assert build_nlp.main(args) == 0
    assert (out / "insights.json").stat().st_mtime_ns == mt
