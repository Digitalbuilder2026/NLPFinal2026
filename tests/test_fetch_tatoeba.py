"""Unit tests for scripts/data/fetch_tatoeba.py (no network)."""
import json

from scripts.data import fetch_tatoeba as ft


def test_no_token_writes_skipped(tmp_path, monkeypatch):
    out = tmp_path / "tatoeba_pairs.json"
    monkeypatch.setattr(ft, "OUT_PATH", out)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert ft.run(200, 2026) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["skipped"] is True and data["reason"] == "HF_TOKEN not set" and data["pairs"] == {}
    assert data["version"] == "1.0.0" and "generated_at" in data


def test_parse_and_select_pairs():
    tsv = ("eng\tspa\tI like tea very much.\tMe gusta mucho el té.\n"
           "eng\tspa\tYes.\tSí.\n"                                   # too short
           "eng\tspa\tI like tea very much.\tMe gusta el té mucho.\n"  # duplicate English
           + "".join(f"eng\tspa\tThis is test sentence number {i}.\tEsta es la frase de prueba {i}.\n" for i in range(30)))
    rows = ft.parse_tsv(tsv)
    pairs = ft.select_pairs(rows, "es", 10, 2026)
    assert len(pairs) == 10
    assert len({p["en"].lower() for p in pairs}) == 10
    assert all(3 <= len(p["en"].split()) <= 25 for p in pairs)
    assert pairs == ft.select_pairs(rows, "es", 10, 2026)       # deterministic
    assert pairs != ft.select_pairs(rows, "es", 10, 7)           # seed matters
    assert set(pairs[0]) == {"id", "en", "tgt"}
