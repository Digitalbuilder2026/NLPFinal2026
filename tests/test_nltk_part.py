"""Tests for scripts/nlp/nltk_part.py (NLTK data must be in NLTK_DATA; no network)."""
import copy

import pytest

from scripts.common import read_json, validate, ROOT
from scripts.nlp import nltk_part as n

SAMPLE = read_json(ROOT / "schemas/examples/sample.example.json")


def _city(city):
    return [r for r in SAMPLE["reviews"] if r["city"] == city]


def test_sentences_and_tokens_per_language():
    assert len(n.sentences("Where is the station? I love it.", "en")) == 2
    assert len(n.sentences("¿Dónde está la estación? Me encanta.", "es")) == 2
    assert n.tokens("Où est l'hôtel ?", "fr")[:4] == ["Où", "est", "l'", "hôtel"]
    assert n.tokens("Dov’è l'albergo?", "it")[:4] == ["Dov'", "è", "l'", "albergo"]
    with pytest.raises(ValueError):
        n.tokens("hola", "de")


def test_normalize_keeps_domain_words_drops_stopwords():
    out = n.normalize(n.tokens("The staff would get us a room and breakfast, also 12 Euros.", "en"))
    assert out == ["staff", "room", "breakfast", "euros"]
    assert n.normalize(["L'", "hôtel", "est", "propre"], "fr") == ["hôtel", "propre"]


def test_vader_signs_and_labels():
    assert n.vader("The room was dirty and the staff was rude!")["compound"] <= -0.5
    assert n.vader("Wonderful hotel, friendly staff, great breakfast!")["compound"] >= 0.5
    assert set(n.vader("ok")) == {"neg", "neu", "pos", "compound"}
    assert (n.vader_label(0.05), n.vader_label(-0.05), n.vader_label(0.0)) == ("pos", "neg", "neu")


def test_blocks_validate_against_insights_schema():
    cities = {}
    for c in ("Barcelona", "Milan", "Paris"):
        revs = _city(c)
        cities[c] = {
            "n_reviews": len(revs),
            "avg_reviewer_score": 7.0,
            "nltk": n.city_nltk_block(revs),
            "vader": n.city_vader_block(revs),
            "spacy": {"entities": [], "brands": [], "landmarks": [], "transport": [], "aspects": [], "aspect_pairs": []},
        }
    doc = {
        "version": "1.0.0", "generated_at": "2026-12-03T12:00:00Z",
        "corpus": {"dataset": "x", "revision": "r", "seed": 2026, "per_city": 4, "n_reviews": 12},
        "models": {"nltk": "3.10.4", "spacy": "en_core_web_sm-3.8.0"},
        "cities": cities,
    }
    validate(doc, "insights")
    assert cities["Barcelona"]["nltk"]["top_words"][0]["count"] >= 1


def test_vader_block_counts_consistent():
    v = n.city_vader_block(SAMPLE["reviews"])
    assert sum(v["label_counts"].values()) == v["n_sentences"]
    assert v["mean_compound_positive_field"] > v["mean_compound_negative_field"]


def test_bleu_chrf():
    h = ["the room is very clean", "where is the train station"]
    assert n.corpus_bleu_score(h, h, "en") == 100.0
    assert n.corpus_chrf_score(h, h, "en") == 100.0
    assert n.corpus_bleu_score(["a b c d e"], [["x y z w v"]], "en") < 5
    assert n.corpus_bleu_score([], [], "en") == 0.0
    # case-insensitive BLEU, multi-reference accepted
    assert n.corpus_bleu_score(["Hola mundo bonito hoy"], [["hola mundo bonito hoy", "otra"]], "es") == 100.0
    with pytest.raises(ValueError):
        n.corpus_bleu_score(["a"], ["a", "b"], "en")


def test_collocations_deterministic_and_filtered():
    revs = copy.deepcopy(SAMPLE["reviews"]) * 3
    a = n.mine_collocations(revs, top_n=20, min_freq=2)
    b = n.mine_collocations(revs, top_n=20, min_freq=2)
    assert a == b and a
    assert all(i["count"] >= 2 and i["n"] in (2, 3) for i in a)
    assert all(" " in i["term"] and "None" not in i["term"] for i in a)
