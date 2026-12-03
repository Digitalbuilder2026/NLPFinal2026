"""Shared masking cases (scripts/mt/masking_cases.json) - same file is run by web/scripts/test-entities.mjs."""
import json
from pathlib import Path

import pytest

from scripts.mt import masking

CASES = json.loads((Path(__file__).resolve().parent.parent / "scripts/mt/masking_cases.json").read_text("utf-8"))
ENTRIES = CASES["entries"]


@pytest.mark.parametrize("case", CASES["mask_cases"], ids=lambda c: c["name"])
def test_mask_cases(case):
    masked, mapping = masking.mask(case["text"], ENTRIES)
    assert masked == case["masked"]
    spans = masking.find_entities(case["text"], ENTRIES)
    assert spans == case["entities"]
    assert [m["text"] for m in mapping] == [e["text"] for e in case["entities"] if e["mask"]]
    assert [m["placeholder"] for m in mapping] == [f"XENT{i}X" for i in range(len(mapping))]


@pytest.mark.parametrize("case", CASES["unmask_cases"], ids=lambda c: c["name"])
def test_unmask_cases(case):
    d = masking.unmask_detail(case["text"], case["mapping"])
    assert d["text"] == case["expected"]
    assert d["ok"] is case["ok"]
    assert d["missing"] == case["missing"]
    assert d["duplicated"] == case["duplicated"]
    assert masking.unmask(case["text"], case["mapping"]) == (case["expected"], case["ok"])


def test_case_count_minimum():
    assert len(CASES["mask_cases"]) + len(CASES["unmask_cases"]) >= 15


def test_translate_with_masking_fallback():
    calls = []

    def fake(texts, direction):
        calls.append(list(texts))
        # First call: drop the placeholder in the 2nd sentence; second (fallback) call: plain.
        return [t.replace("XENT0X", "") if "Hilton" not in t and "XENT0X" in t and "bad" in t else t for t in texts]

    ents = [{"text": "Hilton", "label": "BRAND", "mask": True}]
    res = masking.translate_with_masking(["Go to Hilton now", "bad Hilton"], "en-es", ents, fake)
    assert res[0]["output"] == "Go to Hilton now" and res[0]["fallback"] is False
    assert res[1]["fallback"] is True and res[1]["output"] == "bad Hilton"
    assert calls[0] == ["Go to XENT0X now", "bad XENT0X"] and calls[1] == ["bad Hilton"]
