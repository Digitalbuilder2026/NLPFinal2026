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


def test_dedupe_target_side_and_u2028():
    tsv = ("eng\tspa\tI like tea very much.\tMe gusta mucho el té.\n"
           "eng\tspa\tI really like tea so much.\tMe gusta mucho el té.\n"          # same target: dropped
           "eng\tspa\tLine one   line two here.\tUna frase con separador raro.\r\n")
    rows = ft.parse_tsv(tsv)
    assert len(rows) == 3 and rows[2][1].startswith("Una")   # U+2028 does not split a row
    pairs = ft.select_pairs(rows, "es", 10, 2026)
    assert len({p["tgt"].lower() for p in pairs}) == len(pairs) == 2


def test_pinned_revision():
    assert ft.REVISION == "f337793bd1dbb50077995b8df53e16bc58451f33"
