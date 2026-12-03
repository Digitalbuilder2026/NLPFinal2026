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


def test_ner_templates_grammatical_and_word_boundary():
    cities = {"Paris": {"spacy": {"landmarks": [{"text": "Louvre", "label": "LANDMARK", "count": 9},
                                                  {"text": "Notre-Dame", "label": "LANDMARK", "count": 8}],
                                  "transport": [{"text": "Gare de Lyon", "label": "TRANSPORT", "count": 5}]}},
              "Barcelona": {"spacy": {"landmarks": [{"text": "Rambla", "label": "LANDMARK", "count": 9}],
                                      "transport": [{"text": "Aerobus", "label": "TRANSPORT", "count": 4}]}}}
    existing = [{"en": "Where is the ramblas hotel?"}]       # "Rambla" is NOT a whole word there
    out = {e["source"]: e["en"] for e in build_nlp.ner_entries(cities, existing, {})}
    assert out["ner:Louvre"] == "How do I get to the Louvre?"
    assert out["ner:Notre-Dame"] == "Is Notre-Dame far from here?"
    assert out["ner:Gare de Lyon"] == "Which metro line goes to Gare de Lyon?"
    assert out["ner:Rambla"] == "How do I get to Rambla?"
    assert out["ner:Aerobus"] == "Where can I catch the Aerobus?"


def test_ner_mask_false_canonical_skipped():
    cities = {"Milan": {"spacy": {"landmarks": [{"text": "Duomo", "label": "LANDMARK", "count": 9}], "transport": []}}}
    assert build_nlp.ner_entries(cities, [], {"duomo": False}) == []


def test_stamp_changes_with_inputs_and_svg_check(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text("1"); b.write_text("2")
    s1 = build_nlp._stamp(a, b)
    assert s1 == build_nlp._stamp(a, b)
    a.write_text("3")
    assert s1 != build_nlp._stamp(a, b)
    base = tmp_path / "base.json"
    base.write_text(json.dumps({"entries": [{"svg": "svg/p001.svg"}]}))
    assert not build_nlp._svgs_complete(base, tmp_path)
    (tmp_path / "svg").mkdir(); (tmp_path / "svg/p001.svg").write_text("<svg/>")
    assert build_nlp._svgs_complete(base, tmp_path)
