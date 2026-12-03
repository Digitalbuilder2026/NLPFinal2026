"""Tests for scripts/build_lemmas.py (owner: spacy-expert)."""
import json
import shutil
from pathlib import Path

from scripts import build_lemmas
from scripts.common import validate

ROOT = Path(__file__).resolve().parent.parent


def test_build_lemmas_from_example_phrasebook(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    shutil.copy(ROOT / "schemas/examples/phrasebook.example.json", data / "phrasebook.json")
    build = tmp_path / "build"
    build.mkdir()
    rc = build_lemmas.main(["--out", str(data), "--build-dir", str(build),
                            "--pairs", str(tmp_path / "none.json")])
    assert rc == 0
    for lang in ("en", "es", "it", "fr"):
        doc = json.loads((data / f"lemmas_{lang}.json").read_text(encoding="utf-8"))
        validate(doc, "lemmas")
        assert doc["lang"] == lang and doc["stats"]["n_entries"] == len(doc["entries"]) > 0
        assert sum(doc["stats"]["sources"].values()) == doc["stats"]["n_entries"]
    en = json.loads((data / "lemmas_en.json").read_text())["entries"]
    assert en["is"]["lemma"] == "be"
    # second run is a no-op (stamp matches)
    before = (data / "lemmas_en.json").stat().st_mtime_ns
    build_lemmas.main(["--out", str(data), "--build-dir", str(build), "--pairs", str(tmp_path / "none.json")])
    assert (data / "lemmas_en.json").stat().st_mtime_ns == before


def test_walk_strings_tolerates_shapes():
    obj = {"pairs": [{"en": "a b", "es": "c"}, {"EN": "d"}], "meta": {"x": 1}}
    assert list(build_lemmas._walk_strings(obj, "en")) == ["a b", "d"]


def _run(data, build, *extra):
    return build_lemmas.main(["--out", str(data), "--build-dir", str(build),
                              "--pairs", str(data.parent / "none.json"), "--langs", "en", *extra])


def test_stamp_skip_force_and_invalidation(tmp_path, capsys):
    data, build = tmp_path / "data", tmp_path / "build"
    data.mkdir()
    build.mkdir()
    pb = json.loads((ROOT / "schemas/examples/phrasebook.example.json").read_text(encoding="utf-8"))
    (data / "phrasebook.json").write_text(json.dumps(pb), encoding="utf-8")
    out = data / "lemmas_en.json"

    _run(data, build)
    assert out.exists()
    capsys.readouterr()

    # unchanged inputs -> skipped, file untouched
    m0 = out.stat().st_mtime_ns
    _run(data, build)
    assert "up to date, skipped" in capsys.readouterr().out
    assert out.stat().st_mtime_ns == m0

    # only generated_at changes (phrasebook rewritten by the build) -> still skipped
    pb["generated_at"] = "2099-01-01T00:00:00Z"
    (data / "phrasebook.json").write_text(json.dumps(pb), encoding="utf-8")
    _run(data, build)
    assert "up to date, skipped" in capsys.readouterr().out

    # --force reruns
    _run(data, build, "--force")
    assert out.stat().st_mtime_ns != m0

    # missing output -> rebuilt even though the stamp matches
    out.unlink()
    _run(data, build)
    assert out.exists()

    # real content change -> rebuilt
    m1 = out.stat().st_mtime_ns
    pb["entries"][0]["en"] = pb["entries"][0]["en"] + " Zyxxyq"
    (data / "phrasebook.json").write_text(json.dumps(pb), encoding="utf-8")
    _run(data, build)
    assert out.stat().st_mtime_ns != m1
    assert "zyxxyq" in json.loads(out.read_text(encoding="utf-8"))["entries"]
