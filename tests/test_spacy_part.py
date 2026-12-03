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


# ----------------------------------------------------------------- W2b review fixes (R4 #1-#9, R5 #1-#3, #13)

def _pat(text):
    return {p["pattern"]: p for p in sp.load_patterns()}[text]


def _entries_for(reviews=(), counts=None):
    return sp.build_gazetteer_entries(counts or {}, list(reviews), min_ner_count=3)


def _hotel_reviews(names, n=1):
    return [{"city": "Paris", "hotel_name": nm, "positive_text": "", "negative_text": ""}
            for nm in names for _ in range(n)]


def test_la_scala_bare_not_masked_but_teatro_alla_scala_kept():            # R4 #1
    from scripts.mt import masking
    pats = {p["pattern"].lower() for p in sp.load_patterns()}
    assert "la scala" not in pats and "teatro alla scala" in pats
    entries = _entries_for()
    assert masking.find_entities("La scala era ripida", entries) == []
    assert _pat("Monumentale")["mask"] is False


def test_descriptive_names_highlight_only_cores_masked():                  # R4 #2 / R5 #4
    for name in ["Eiffel Tower", "Barcelona Airport", "Gothic Quarter", "Milan Cathedral", "Luxembourg Gardens",
                 "Sforza Castle", "Boqueria Market", "Teatro alla Scala", "Magic Fountain", "Vertical Forest",
                 "Last Supper", "Barcelona Metro", "Port Vell", "Paris Opera", "Tour Eiffel", "Torre Eiffel",
                 "Aeropuerto de Barcelona", "Cimitero Monumentale", "Louvre Museum"]:
        assert _pat(name)["mask"] is False, name
    for core in ["Eiffel", "Sforza", "Louvre", "Malpensa", "Charles de Gaulle", "Sagrada Familia", "Güell"]:
        assert _pat(core)["mask"] is True, core
    assert _pat("Musée d'Orsay")["mask"] is True            # used verbatim in English
    from scripts.mt import masking
    out, _ = masking.mask("We saw the Eiffel Tower and Sforza Castle.", _entries_for())
    assert out == "We saw the Eiffel Tower and Sforza Castle."   # W3c masking: mask:false names win the span, shorter cores do not mask inside


def test_ambiguous_names_not_masked():                                      # R4 #9 / R5 #2
    for name in ["Hotel Una", "Bastille", "Campanile", "Adagio", "Mercure", "Ibis", "Pullman", "Italo", "Seine"]:
        assert _pat(name)["mask"] is False, name
    assert _pat("Ibis Styles")["mask"] is True


def test_brand_canonical_variants_only():                                   # R4 #8
    assert _pat("Hilton Garden Inn")["canonical"] == "Hilton Garden Inn"
    assert _pat("DoubleTree by Hilton")["canonical"] == "DoubleTree by Hilton"
    assert _pat("Hilton Hotels")["canonical"] == "Hilton"
    assert _pat("Melia")["canonical"] == "Meliá" == _pat("Hotel Meliá")["canonical"]
    assert _pat("NH Collection")["canonical"] == "NH Collection"


def test_added_variants_and_exonyms():                                      # R4 #7
    for name in ["Charles-de-Gaulle", "Plaza Cataluña", "Picasso Museum", "Museu Picasso", "Museo Picasso",
                 "Musée Picasso", "Milán", "Parigi", "Cataluña"]:
        _pat(name)
    assert _pat("Parigi")["mask"] is False and _pat("Picasso Museum")["mask"] is False
    assert _pat("Charles-de-Gaulle")["mask"] is True


def test_ruler_ignores_italian_stairs():
    it = sp.load("it")
    assert [e for e in it("La scala era ripida").ents if e.label_ in sp.RULER_LABELS] == []
    assert [e.text for e in it("Siamo andati al Teatro alla Scala").ents if e.label_ == "LANDMARK"] == ["Teatro alla Scala"]


def test_hotel_mojibake_repair_and_drop():                                  # R4 #3 / R5 #1
    assert sp.repair_hotel_name("H tel Balzac") == "Hôtel Balzac"
    assert sp.repair_hotel_name("Amarante Champs Elys es") == "Amarante Champs Élysées"
    assert sp.repair_hotel_name("Best Western Premier Op ra Opal") == "Best Western Premier Opéra Opal"
    assert sp.repair_hotel_name("H tel De Vend me") == "Hôtel De Vendôme"
    assert sp.repair_hotel_name("Hotel Trocad ro") is None or "Trocadéro" in sp.repair_hotel_name("Hotel Trocad ro")
    assert sp.repair_hotel_name("Zzz Xyz tico") is None            # unknown fragment -> drop
    by = {e["text"]: e for e in _entries_for(_hotel_reviews(["H tel Balzac", "Hotel Zorro Qux", "Foo Bar mbit"], 3))}
    assert "Hôtel Balzac" in by and by["Hôtel Balzac"]["mask"] is True
    assert not any(" tel" in t or "mbit" in t for t in by)


def test_hotel_filters():                                                   # R4 #4 / R5 #2
    by = {e["text"]: e for e in _entries_for(_hotel_reviews(["Le A", "Vice Versa", "Grand Hotel", "Zorbax",
                                                            "Hotel Arts Barcelona"]))}
    assert "Le A" not in by                                       # no informative token
    assert by["Vice Versa"]["mask"] is False and by["Grand Hotel"]["mask"] is False
    assert by["Zorbax"]["mask"] is False                          # single token, count 1 < 3
    assert by["Hotel Arts Barcelona"]["mask"] is True
    by3 = {e["text"]: e for e in _entries_for(_hotel_reviews(["Zorbax"], 3))}
    assert by3["Zorbax"]["mask"] is True


def test_ner_entries_highlight_only_and_org_filters():                      # R4 #5 / R5 #3
    counts = {("Zorbax Tower", "ORG", "Paris"): 9, ("XL", "ORG", "Paris"): 20, ("Wireless", "ORG", "Paris"): 20,
              ("Agat", "ORG", "Paris"): 3, ("Lisbon", "GPE", "Paris"): 9, ("Quuxville Hall", "FAC", "Paris"): 7}
    by = {e["text"]: e for e in _entries_for(counts=counts)}
    assert by["Zorbax Tower"]["mask"] is False and by["Quuxville Hall"]["mask"] is False
    assert by["Lisbon"]["mask"] is False
    assert "XL" not in by and "Wireless" not in by and "Agat" not in by


def test_phrase_info_and_svg_accept_parsed_doc(nlp):                        # R5 #13
    doc = nlp("Where is the train station?")
    assert sp.phrase_info(nlp, "", doc=doc) == sp.phrase_info(nlp, "Where is the train station?")
    assert sp.dep_svg(nlp, "", doc=doc).startswith("<svg")


# ----------------------------------------------------------------- W3c-SPACY-2: leading articles

@pytest.mark.parametrize("raw,want", [
    ("the Westin", "Westin"), ("The Marais", "Marais"), ("il Duomo", "Duomo"), ("Il Duomo", "Duomo"),
    ("la Barceloneta", "Barceloneta"), ("Le Louvre", "Louvre"), ("L'Ultima Cena", "Ultima Cena"),
    ("l’Ultima Cena", "Ultima Cena"), ("gli Uffizi", "Uffizi"), ("Los Gigantes", "Gigantes"), ("un Hotel Arts", "Hotel Arts"),
    ("UNA Hotels", "UNA Hotels"),                       # brand, not the article
    ("La Rambla", "La Rambla"), ("Las Ramblas", "Las Ramblas"), ("Les Invalides", "Les Invalides"),
    ("La Pedrera", "La Pedrera"), ("La Boqueria Market", "La Boqueria Market"), ("Le Marais", "Le Marais"),
    ("El Born", "El Born"), ("L'Eixample", "L'Eixample"), ("La Défense", "La Défense"),
    ("Le Méridien", "Le Méridien"),
])
def test_strip_leading_article(raw, want):
    assert sp.strip_leading_article(raw) == want


def test_patterns_have_no_stripped_articles():
    texts = [p["pattern"] for p in sp.load_patterns() if isinstance(p["pattern"], str)]
    assert all(sp.strip_leading_article(t) == t for t in texts)          # idempotent: nothing left to strip
    keys = [(t.lower(), p["label"]) for t, p in zip(texts, [q for q in sp.load_patterns() if isinstance(q["pattern"], str)])]
    assert len(keys) == len(set(keys))                                    # deduplicated
    for kept in ("La Rambla", "La Pedrera", "Les Invalides", "Le Marais", "El Born"):
        assert kept in texts
    for gone in ("The Westin", "Il Duomo", "La Barceloneta", "The Marais", "Le Louvre"):
        assert gone not in texts


def test_gazetteer_strips_articles_and_merges_masks():
    counts = {("the Isola Verde", "FAC", "Milan"): 4, ("Isola Verde", "FAC", "Milan"): 2, ("la Rambla", "LANDMARK", "Barcelona"): 3,
              ("La Rambla", "LANDMARK", "Barcelona"): 3, ("the Hotel Zed", "ORG", "Paris"): 6}
    reviews = _hotel_reviews(["The Westin Palace"], 4) + _hotel_reviews(["Westin Palace"], 3) + _hotel_reviews(["Le Meurice"], 5)
    by = {e["text"].lower(): e for e in _entries_for(reviews, counts)}
    assert "the westin palace" not in by and by["westin palace"]["count"] == 7 and by["westin palace"]["source"] == "dataset"
    assert "le meurice" in by and "meurice" not in by                    # French hotel article is part of the name
    assert by["isola verde"]["count"] == 6 and "the isola verde" not in by
    assert "hotel zed" in by or "the hotel zed" not in by
    assert not any(e["text"].lower().startswith(("the ", "il ", "lo ", "gli ")) for e in by.values())
    assert "la rambla" in by and by["la rambla"]["source"] == "ruler"


def test_gazetteer_dedupe_keeps_mask_false():
    # "Le Louvre"-style collision: a stripped duplicate with mask False must make the merged entry mask False.
    sp._PATTERN_CACHE.clear()
    orig = sp.load_patterns
    pats = [{"label": "LANDMARK", "pattern": "Duomo", "city": "Milan", "mask": True},
            {"label": "LANDMARK", "pattern": "Il Duomo", "city": "Milan", "mask": False}]
    sp.load_patterns = lambda path=None: pats
    try:
        by = {e["text"]: e for e in _entries_for()}
    finally:
        sp.load_patterns = orig
    assert by["Duomo"]["mask"] is False and "Il Duomo" not in by


def test_barcelo_mojibake_repaired():
    assert sp.repair_hotel_name("Barcel Raval") == "Barcel\u00f3 Raval"
    by = {e["text"]: e for e in _entries_for(_hotel_reviews(["Barcel Raval", "Barcel Sants"], 5))}
    assert by["Barcel\u00f3 Raval"]["label"] == "HOTEL" and "Barcel Raval" not in by
