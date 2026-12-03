"""Tests for scripts/nlp/spacy_part.py (owner: spacy-expert). Needs the installed *_sm models."""
import json
from pathlib import Path

import pytest

from scripts.common import validate
from scripts.nlp import spacy_part as sp

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def nlp():
    return sp.load("en")


def stub_sentiment(text: str) -> float:
    t = text.lower()
    if any(w in t for w in ("noisy", "dirty", "bad")):
        return -0.5
    if any(w in t for w in ("great", "clean", "good")):
        return 0.6
    return 0.0


def test_patterns_file_shape_and_coverage():
    pats = json.loads(sp.PATTERNS_PATH.read_text(encoding="utf-8"))["patterns"]
    brands = {p["canonical"] for p in pats if p["label"] == "BRAND"}
    assert len(brands) >= 25
    for city in ("Barcelona", "Milan", "Paris"):
        lm = {p["canonical"] for p in pats if p["label"] == "LANDMARK" and p["city"] == city}
        assert len(lm) >= 15, city
        assert any(p["label"] == "TRANSPORT" and p["city"] == city for p in pats)
    bare = [p for p in pats if p["pattern"] == "Metro"][0]
    assert bare["mask"] is False


def test_ruler_finds_brands_landmarks_transport(nlp):
    doc = nlp("We stayed at the NH near the Sagrada Familia and took the train from Gare de Lyon.")
    found = {(e.text, e.label_) for e in doc.ents}
    assert ("NH", "BRAND") in found
    assert ("Sagrada Familia", "LANDMARK") in found
    assert ("Gare de Lyon", "TRANSPORT") in found


def test_ruler_word_boundary_and_case(nlp):
    doc = nlp("The NHS is not a hotel, but nh collection is.")
    labels = [(e.text, e.label_) for e in doc.ents]
    assert not any(t == "NHS" and l == "BRAND" for t, l in labels)
    assert any(l == "BRAND" and t.lower() == "nh collection" for t, l in labels)


def test_ruler_canonical_id(nlp):
    doc = nlp("The Tour Eiffel was lit up.")
    ents = [e for e in doc.ents if e.label_ == "LANDMARK"]
    assert ents and ents[0].ent_id_ == "Eiffel Tower"


def test_model_id(nlp):
    assert sp.model_id(nlp).startswith("en_core_web_sm-3.")


REVIEWS = [
    {"id": f"BCN-{i:05d}", "city": "Barcelona", "hotel_name": "Hotel Arts Barcelona",
     "reviewer_score": 8.0, "score_label": "neu",
     "positive_text": "The breakfast buffet was great. The air conditioning was noisy. Close to La Rambla.",
     "negative_text": "The room was dirty. The dirty bathroom was bad.", "review_date": "2017-01-01"}
    for i in range(6)
]


def test_aspects_and_pairs(nlp):
    res = sp.analyze_corpus(nlp, REVIEWS, stub_sentiment)
    c = res["cities"]["Barcelona"]
    aspects = {a["aspect"]: a for a in c["aspects"]}
    assert "breakfast buffet" in aspects and "air conditioning" in aspects
    assert aspects["air conditioning"]["mean_compound"] < 0
    assert aspects["breakfast buffet"]["mean_compound"] > 0
    assert aspects["breakfast buffet"]["negative_field_share"] == 0
    assert aspects["bathroom"]["negative_field_share"] == 1
    pairs = {(p["modifier"], p["head"]) for p in c["aspect_pairs"]}
    assert ("dirty", "bathroom") in pairs      # amod
    assert ("dirty", "room") in pairs          # acomp: "The room was dirty"
    assert ("noisy", "conditioning") in pairs or ("noisy", "air") in pairs
    assert any(l["text"] == "La Rambla" for l in c["landmarks"])
    assert res["entity_counts"][("La Rambla", "LANDMARK", "Barcelona")] == 6


def test_gazetteer_entries_validate(nlp):
    res = sp.analyze_corpus(nlp, REVIEWS, stub_sentiment)
    entries = sp.build_gazetteer_entries(res["entity_counts"], REVIEWS, min_ner_count=3)
    schema = json.loads((ROOT / "schemas/gazetteer.schema.json").read_text())
    item = schema["properties"]["entries"]["items"]
    import jsonschema
    for e in entries:
        jsonschema.validate(e, item, format_checker=jsonschema.FormatChecker())
    by = {e["text"]: e for e in entries}
    assert by["Hotel Arts Barcelona"]["label"] == "HOTEL" and by["Hotel Arts Barcelona"]["count"] == 6
    assert by["La Rambla"]["count"] == 6 and by["La Rambla"]["source"] == "ruler"
    assert by["Metro"]["mask"] is False
    lens = [len(e["text"]) for e in entries]
    assert lens == sorted(lens, reverse=True)
    assert len({e["text"].lower() for e in entries}) == len(entries)


def test_phrase_info(nlp):
    info = sp.phrase_info(nlp, "Where is the train station?")
    assert info["lemmas"] == ["where", "be", "the", "train", "station"]
    assert info["noun_chunks"] == ["the train station"]


def test_dep_svg(nlp):
    svg = sp.dep_svg(nlp, "Is breakfast included in the price?")
    assert svg.startswith("<svg") and 'xmlns="http://www.w3.org/2000/svg"' in svg
    assert svg.rstrip().endswith("</svg>")


def test_lexicon_lemmas():
    it = sp.load("it", with_ruler=False)
    lex = sp.lexicon(it, ["Andiamo alla stazione.", "Vanno in albergo."])
    assert lex["andiamo"]["lemma"] == "andare"
    assert lex["vanno"]["lemma"] == "andare"
    assert "." not in lex
    assert sp.decapitalize_sentence_starts("Andiamo a NH. ¿Dónde Milano?") == "andiamo a NH. ¿dónde Milano?"
    for v in lex.values():
        assert v["pos"] in sp.UPOS


def test_ruler_other_languages():
    fr = sp.load("fr")
    doc = fr("Nous avons visité la Tour Eiffel puis la Gare du Nord.")
    assert {e.label_ for e in doc.ents} >= {"LANDMARK", "TRANSPORT"}
