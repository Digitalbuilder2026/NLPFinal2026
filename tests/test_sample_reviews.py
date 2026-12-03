"""Unit tests for scripts/data/sample_reviews.py (tiny in-memory frame, no network)."""
import json

import pandas as pd
import pytest

from scripts.common import validate
from scripts.data import sample_reviews as sr


def _frame(n_per_city=12):
    rows = []
    addr = {"Barcelona": "Carrer X 1 08019 Barcelona Spain", "Milan": "Via Y 2 20100 Milan Italy",
            "Paris": "Rue Z 3 75001 Paris France"}
    for city, a in addr.items():
        for i in range(n_per_city):
            rows.append({"Hotel_Address": a, "Hotel_Name": f" Hotel {city} {i % 3} ",
                         "Review_Date": f"{(i % 12) + 1}/{(i % 27) + 1}/2016",
                         "Positive_Review": " Great  location and café " if i % 2 else "No Positive",
                         "Negative_Review": "No Negative" if i % 3 == 0 else f"Noisy room number {i}",
                         "Reviewer_Score": [3.3, 5.9, 6.0, 7.5, 8.4, 8.5, 10.0][i % 7]})
    rows.append({"Hotel_Address": "1 Baker St London United Kingdom", "Hotel_Name": "L", "Review_Date": "1/1/2016",
                 "Positive_Review": "ok", "Negative_Review": "ok", "Reviewer_Score": 8.0})
    rows.append({"Hotel_Address": "Via W 9 Milan Italy", "Hotel_Name": "Empty", "Review_Date": "1/1/2016",
                 "Positive_Review": "No Positive", "Negative_Review": " nothing ", "Reviewer_Score": 8.0})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("addr,city", [
    ("Carrer de Mallorca 1 08019 Barcelona Spain", "Barcelona"),
    ("Via Foo 3 20100 Milan Italy", "Milan"),
    ("10 Rue Bar 75008 Paris France", "Paris"),
    ("1 Baker Street London United Kingdom", "London"),
    ("x y", None),
])
def test_extract_city(addr, city):
    assert sr.extract_city(addr) == city


@pytest.mark.parametrize("raw,clean", [
    (" No Negative ", ""), ("no positive", ""), ("Nothing", ""), ("nothing.", ""), ("N A", ""), ("NA", ""),
    ("None", ""), (None, ""), (float("nan"), ""),
    ("  Lovely   room \n and  view ", "Lovely room and view"),
    ("Nothing special about it", "Nothing special about it"),
])
def test_clean_text(raw, clean):
    assert sr.clean_text(raw) == clean


def test_clean_text_nfc():
    assert sr.clean_text("café") == "café"


@pytest.mark.parametrize("score,label", [(0, "neg"), (5.9, "neg"), (6.0, "neu"), (8.4, "neu"), (8.5, "pos"), (10, "pos")])
def test_score_label(score, label):
    assert sr.score_label(score) == label


def test_prepare_filters_and_cleans():
    df, stats = sr.prepare(_frame())
    assert set(df["city"]) == {"Barcelona", "Milan", "Paris"}  # London dropped
    assert not ((df["positive_text"] == "") & (df["negative_text"] == "")).any()  # both-empty dropped
    assert stats["dropped_both_empty"] >= 1
    assert df["review_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}").all()
    assert (df["positive_text"].str.contains("  ")).sum() == 0


def _obj(per_city=5, seed=2026):
    df, _ = sr.prepare(_frame())
    src = {"dataset": sr.DATASET, "revision": "test", "file": "x", "license_note": "t"}
    return sr.build_sample_obj(df, per_city, seed, src)


def test_output_validates_and_ids():
    obj = _obj()
    validate(obj, "sample")
    assert obj["counts"] == {"Barcelona": 5, "Milan": 5, "Paris": 5}
    assert [r["id"] for r in obj["reviews"] if r["city"] == "Milan"] == [f"MIL-{i:05d}" for i in range(1, 6)]
    assert all(r["score_label"] == sr.score_label(r["reviewer_score"]) for r in obj["reviews"])


def test_determinism_same_seed_and_row_order_independent():
    a = _obj(seed=7)["reviews"]
    df, _ = sr.prepare(_frame().sample(frac=1, random_state=1))  # shuffled source order
    src = {"dataset": sr.DATASET, "revision": "test", "file": "x", "license_note": "t"}
    b = sr.build_sample_obj(df, 5, 7, src)["reviews"]
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_different_seed_changes_sample():
    assert _obj(seed=1)["reviews"] != _obj(seed=2)["reviews"]


def test_per_city_capped_by_available_rows():
    assert sum(_obj(per_city=1000)["counts"].values()) <= 3 * 12


# ------------------------------------------------ W2b: contractions, placeholders, cleaning_version
@pytest.mark.parametrize("raw,clean", [
    ("wasn t clean", "wasn't clean"),
    ("The room didn t have a kettle and we couldn t sleep", "The room didn't have a kettle and we couldn't sleep"),
    ("can t complain, won t return, ain t bad", "can't complain, won't return, ain't bad"),
    ("i m happy and we ve been, you re great, it s nice, that s all", "i'm happy and we've been, you're great, it's nice, that's all"),
    ("I d say they ll come and he d go; would ve", "I'd say they'll come and he'd go; would've"),
    ("Don t go, DIDN T work", "Don't go, DIDN'T work"),
    ("hotel s lobby at 5 p m and the d", "hotel s lobby at 5 p m and the d"),   # not whitelisted: untouched
    ("didn't already", "didn't already"),                                       # idempotent
])
def test_restore_contractions(raw, clean):
    assert sr.restore_contractions(raw) == clean
    assert sr.restore_contractions(clean) == clean


def test_clean_text_restores_contractions_and_nfc():
    assert sr.clean_text("  wasn t   clean ") == "wasn't clean"


@pytest.mark.parametrize("raw", ["No complaints", "nil", "Nothing really", "Nothing at all.", "absolutely nothing",
                                 "No Comment", "Nothing to complain about", "N/A"])
def test_more_placeholders(raw):
    assert sr.clean_text(raw) == ""


def test_is_current_checks_cleaning_version(tmp_path, monkeypatch):
    src = {"dataset": sr.DATASET, "revision": sr.expected_revision(), "file": sr.PARQUET_FILE, "license_note": "t"}
    df, _ = sr.prepare(_frame())
    obj = sr.build_sample_obj(df, 5, 2026, src)
    monkeypatch.setattr(sr, "OUT_PATH", tmp_path / "sample.json")
    monkeypatch.setattr(sr, "STATS_PATH", tmp_path / "sample_stats.json")
    (tmp_path / "sample.json").write_text(json.dumps(obj), encoding="utf-8")
    (tmp_path / "sample_stats.json").write_text(json.dumps({"cleaning_version": sr.CLEANING_VERSION}), encoding="utf-8")
    assert sr.is_current(5, 2026)
    (tmp_path / "sample_stats.json").write_text(json.dumps({"cleaning_version": sr.CLEANING_VERSION - 1}), encoding="utf-8")
    assert not sr.is_current(5, 2026)
    (tmp_path / "sample_stats.json").unlink()
    assert not sr.is_current(5, 2026)
