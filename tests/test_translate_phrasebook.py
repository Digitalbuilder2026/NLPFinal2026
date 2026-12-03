import json
from pathlib import Path

from scripts import translate_phrasebook as tp
from scripts.common import validate

EXAMPLE = Path(__file__).resolve().parent.parent / "schemas/examples/phrasebook.example.json"


def _base():
    ex = json.loads(EXAMPLE.read_text("utf-8"))
    return {"version": ex["version"], "generated_at": ex["generated_at"], "categories": ex["categories"],
            "entries": [{k: v for k, v in e.items() if k != "translations"} for e in ex["entries"]]}


def test_build_validates_against_schema():
    seen = []

    def fake(texts, direction):
        seen.append(direction)
        return [f"[{direction}] {t}" for t in texts]

    result, stats = tp.build(_base(), [], translate_fn=fake)
    validate(result, "phrasebook")
    assert seen == ["en-es", "en-it", "en-fr"]
    e0 = result["entries"][0]
    assert e0["translations"]["it"].startswith("[en-it] ")
    assert set(result["models"]) == {"en-es", "en-it", "en-fr"}
    assert all("@" in v for v in result["models"].values())
    assert stats["es"]["fallback"] == 0


def test_masking_is_applied_and_restored():
    base = _base()
    base["entries"][0]["en"] = "Where is the Sagrada Familia?"
    ents = [{"text": "Sagrada Familia", "label": "LANDMARK", "mask": True}]
    sent = []

    def fake(texts, direction):
        sent.extend(texts)
        return [t.replace("Where is", "Dónde está") for t in texts]

    result, stats = tp.build(base, ents, translate_fn=fake)
    assert "Where is the XENT0X?" in sent
    assert result["entries"][0]["translations"]["es"] == "Dónde está the Sagrada Familia?"
    assert stats["es"]["masked"] >= 1
