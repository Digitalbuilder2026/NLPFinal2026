import pytest

from scripts.mt import marian


def test_pins_cover_all_directions():
    assert set(marian.REVISIONS) == set(marian.MODEL_IDS) == set(marian.BROWSER_REVISIONS) == set(marian.BROWSER_IDS)
    assert all(len(v) == 40 for v in [*marian.REVISIONS.values(), *marian.BROWSER_REVISIONS.values()])
    assert marian.model_label("en-es").startswith("Helsinki-NLP/opus-mt-en-es@")


@pytest.mark.slow
def test_en_es_station():
    out = marian.translate(["Where is the train station?"], "en-es")
    assert "estación" in out[0].lower()
