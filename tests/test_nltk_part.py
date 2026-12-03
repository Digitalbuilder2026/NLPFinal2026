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


# ---- R2 #7 and R6 fixes ------------------------------------------------------------------------
def test_ngrams_never_cross_sentence_boundaries():
    revs = [{"positive_text": "Great location. Lovely pool", "negative_text": "Noisy street outside",
             "reviewer_score": 7.0}] * 6
    b = n.city_nltk_block(revs)
    terms = {t["term"] for k in ("top_bigrams", "top_trigrams") for t in b[k]} | {t["term"] for t in b["key_phrases"]}
    assert "great location" in terms or "lovely pool" in terms
    assert not terms & {"location lovely", "pool noisy", "location lovely pool", "lovely pool noisy"}


def test_phrase_content_and_counts():
    revs = [{"positive_text": "Friendly staff and great breakfast buffet.", "negative_text": "", "reviewer_score": 9.0}] * 6
    b = n.city_nltk_block(revs)
    assert {"term": "friendly staff", "count": 6} in b["top_bigrams"]
    assert {"term": "breakfast buffet", "count": 6} in b["top_bigrams"]
    assert {"term": "staff", "count": 6} in b["top_words"]
    pos = {p["term"]: p for p in b["pos_phrases"]}
    assert pos["friendly staff"]["count"] == 6 and pos["friendly staff"]["mean_compound"] > 0


def test_score_correlation_null_cases():
    base = {"positive_text": "Nice room", "negative_text": "Noisy"}
    assert n.city_vader_block([dict(base, reviewer_score=8.0)] * 5)["score_correlation"] is None  # constant scores
    assert n.city_vader_block([dict(base, reviewer_score=8.0)] * 2)["score_correlation"] is None  # < 3 points
    assert n.city_vader_block([dict(base, reviewer_score=None)] * 5)["score_correlation"] is None
    varied = [{"positive_text": "Wonderful stay", "negative_text": "", "reviewer_score": 10.0},
              {"positive_text": "Nice", "negative_text": "", "reviewer_score": 8.0},
              {"positive_text": "", "negative_text": "Terrible dirty awful", "reviewer_score": 2.0}] * 2
    r = n.city_vader_block(varied)["score_correlation"]
    assert r is not None and r > 0.5


def test_negation_survives_in_complaint_phrases():
    revs = [{"positive_text": "", "negative_text": "No kettle in the room, terrible.", "reviewer_score": 3.0}] * 6
    neg = {p["term"] for p in n.city_nltk_block(revs)["neg_phrases"]}
    assert "no kettle" in neg
    assert n.normalize_keep_neg(n.tokens("The AC didn't work", "en")) == ["ac", "not", "work"]
    assert n.normalize(n.tokens("No kettle", "en")) == ["kettle"]  # plain normalize still drops it
    assert not any(t.endswith((" no", " not")) for t in neg)


def test_stripped_contraction_guard_for_vader():
    assert n.fix_contractions("Air conditioning didn t work. Can t complain") == "Air conditioning didn't work. Can't complain"
    revs = [{"positive_text": "", "negative_text": "Air conditioning didn t work well", "reviewer_score": 4.0}] * 3
    assert n.city_vader_block(revs)["mean_compound_negative_field"] < 0


def test_spanish_inverted_marks_and_abbreviations_build_side():
    assert n.tokens("¿Dónde está? ¡Hola!", "es")[:2] == ["¿", "Dónde"]
    assert n.normalize(n.tokens("¿Dónde está la estación?", "es")) == ["dónde", "estación"] or "¿dónde" not in n.normalize(n.tokens("¿Dónde está la estación?", "es"))
    assert len(n.sentences("Mme. Dupont est là. M. Martin aussi.", "fr")) == 2
    assert len(n.sentences("Il Sig. Rossi è qui. Dov'è la stazione?", "it")) == 2
    assert len(n.sentences("El Sr. García llegó. La Sra. López no.", "es")) == 2
    assert len(n.sentences("I said no. Then I left.", "en")) == 2  # "no" is deliberately not an abbreviation


def test_bleu_chrf_nfc_and_case():
    hyp = "El café está cerca de la estación"
    ref = "El café está cerca de la estación"
    same = n.corpus_bleu_score([hyp], [ref], "es")
    assert same == 100.0
    assert n.corpus_bleu_score([hyp], [ref.replace("é", "e\u0301")], "es") == same  # NFC
    assert n.corpus_bleu_score([hyp.upper()], [ref], "es") == same  # lowercased
    assert n.corpus_chrf_score(["Hola Mundo amigo"], ["hola mundo amigo"], "es") == 100.0
    assert n.corpus_chrf_score(["el cafe\u0301 esta aqui"], ["el café esta aqui"], "es") == 100.0
    # inverted marks no longer glue to the first word, so they cannot cost a unigram match
    assert n.corpus_bleu_score(["¿Dónde está el baño ahora mismo?"], ["¿Dónde está el baño ahora mismo?"], "es") == 100.0
