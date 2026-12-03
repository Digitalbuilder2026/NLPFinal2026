"""JSON data contracts (doc 07 / docs/08 D2): schemas, examples, negative cases, real build outputs.
Docs: https://python-jsonschema.readthedocs.io/en/stable/validate/ , https://docs.pytest.org/en/stable/
"""
import copy
import json
import random
import re

import pytest
from jsonschema import Draft202012Validator

from conftest import ROOT

SCHEMA_DIR = ROOT / "schemas"
EXAMPLE_DIR = SCHEMA_DIR / "examples"
DATA = ROOT / "web" / "public" / "data"
LANGS = ["en", "es", "it", "fr"]
DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"]
SCHEMA_NAMES = sorted(p.name[: -len(".schema.json")] for p in SCHEMA_DIR.glob("*.schema.json"))


def _example_pairs():
    for p in sorted(EXAMPLE_DIR.glob("*.example.json")):
        stem = p.name[: -len(".example.json")]
        yield stem, ("lemmas" if stem.startswith("lemmas_") else stem)


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- schemas and examples
def test_schemas_exist():
    assert {"eval", "gazetteer", "insights", "lemmas", "phrasebook", "sample"} <= set(SCHEMA_NAMES)


@pytest.mark.parametrize("name", SCHEMA_NAMES)
def test_schema_is_valid_2020_12(name, schemas):
    Draft202012Validator.check_schema(schemas(name))


@pytest.mark.parametrize("stem,schema", list(_example_pairs()))
def test_example_validates(stem, schema, validator):
    errors = list(validator(schema).iter_errors(_load(EXAMPLE_DIR / f"{stem}.example.json")))
    assert not errors, [e.message for e in errors[:3]]


# ---------------------------------------------------------------- negative cases
def _bad(example, schema, validator, mutate):
    obj = copy.deepcopy(_load(EXAMPLE_DIR / f"{example}.example.json"))
    mutate(obj)
    return list(validator(schema).iter_errors(obj))


@pytest.mark.parametrize("example,schema", [
    ("gazetteer", "gazetteer"), ("insights", "insights"), ("phrasebook", "phrasebook"),
    ("eval", "eval"), ("lemmas_en", "lemmas"), ("sample", "sample"),
])
def test_missing_version_fails(example, schema, validator):
    assert _bad(example, schema, validator, lambda o: o.pop("version"))


@pytest.mark.parametrize("example,schema", [
    ("gazetteer", "gazetteer"), ("insights", "insights"), ("phrasebook", "phrasebook"),
    ("eval", "eval"), ("lemmas_en", "lemmas"),
])
@pytest.mark.parametrize("value", ["yesterday", "2026-13-45T99:00:00Z", "2026-12-03"])
def test_bad_generated_at_fails(example, schema, value, validator):
    assert _bad(example, schema, validator, lambda o: o.__setitem__("generated_at", value))


@pytest.mark.parametrize("example,schema", [
    ("gazetteer", "gazetteer"), ("insights", "insights"), ("phrasebook", "phrasebook"),
    ("eval", "eval"), ("lemmas_en", "lemmas"),
])
def test_unknown_top_level_field_fails(example, schema, validator):
    # "no raw extra field": additionalProperties must be false
    assert _bad(example, schema, validator, lambda o: o.__setitem__("raw_reviews", ["x"]))


def test_gazetteer_wrong_label_fails(validator):
    assert _bad("gazetteer", "gazetteer", validator, lambda o: o["entries"][0].__setitem__("label", "PERSON"))


def test_gazetteer_extra_entry_field_fails(validator):
    assert _bad("gazetteer", "gazetteer", validator, lambda o: o["entries"][0].__setitem__("review_text", "x"))


def test_phrasebook_bad_svg_path_fails(validator):
    for bad in ["svg/p1.svg", "../etc/passwd", "https://example.com/p001.svg", "svg/p001.png"]:
        assert _bad("phrasebook", "phrasebook", validator, lambda o, b=bad: o["entries"][0].__setitem__("svg", b)), bad


def test_phrasebook_extra_entry_field_fails(validator):
    assert _bad("phrasebook", "phrasebook", validator, lambda o: o["entries"][0].__setitem__("raw_review", "x"))


def test_eval_missing_direction_fails(validator):
    assert _bad("eval", "eval", validator, lambda o: o["bleu"]["directions"].pop("fr-en"))


def test_version_must_be_1x(validator):
    assert _bad("eval", "eval", validator, lambda o: o.__setitem__("version", "2.0.0"))


# ---------------------------------------------------------------- real build outputs
def _need(path):
    if not path.exists():
        pytest.skip(f"{path.relative_to(ROOT)} not built yet")
    return path


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


OUTPUTS = [("gazetteer", "gazetteer"), ("insights", "insights"), ("phrasebook", "phrasebook"),
           ("eval", "eval")] + [(f"lemmas_{l}", "lemmas") for l in LANGS]


@pytest.mark.build
@pytest.mark.parametrize("fname,schema", OUTPUTS)
def test_output_validates_and_is_small(fname, schema, validator):
    p = _need(DATA / f"{fname}.json")
    assert p.stat().st_size < 1_000_000, f"{p.name} is {p.stat().st_size} bytes (limit 1 MB)"
    errors = list(validator(schema).iter_errors(_load(p)))
    assert not errors, [e.message for e in errors[:3]]


@pytest.mark.build
@pytest.mark.parametrize("l", LANGS)
def test_lemmas_lang_matches_filename(l):
    assert _load(_need(DATA / f"lemmas_{l}.json"))["lang"] == l


@pytest.mark.build
def test_phrasebook_ids_unique_and_svgs_exist():
    d = _load(_need(DATA / "phrasebook.json"))
    ids = [e["id"] for e in d["entries"]]
    assert ids and len(ids) == len(set(ids))
    assert len(ids) <= 120
    for e in d["entries"]:
        svg = DATA / e["svg"]
        assert svg.exists(), f"{e['id']}: missing {e['svg']}"
        assert svg.read_text(encoding="utf-8").lstrip().startswith("<svg"), f"{e['svg']} does not start with <svg"


@pytest.mark.build
def test_gazetteer_unique_text_label():
    d = _load(_need(DATA / "gazetteer.json"))
    keys = [(e["text"].lower(), e["label"]) for e in d["entries"]]
    dupes = {k for k in keys if keys.count(k) > 1}
    assert not dupes, sorted(dupes)[:10]
    assert d["stats"]["n_entries"] == len(d["entries"])


@pytest.mark.build
def test_insights_has_three_cities_with_content():
    d = _load(_need(DATA / "insights.json"))
    assert set(d["cities"]) == {"Barcelona", "Milan", "Paris"}
    for city, c in d["cities"].items():
        assert c["nltk"]["top_words"], f"{city}: top_words empty"
        assert c["nltk"]["key_phrases"], f"{city}: key_phrases empty"
        assert c["spacy"]["aspects"], f"{city}: aspects empty"
        assert c["spacy"]["brands"] or c["spacy"]["landmarks"], f"{city}: no brands/landmarks"


@pytest.mark.build
def test_eval_has_six_directions():
    d = _load(_need(DATA / "eval.json"))
    assert set(d["bleu"]["directions"]) == set(DIRECTIONS)
    assert set(d["models"]) == set(DIRECTIONS)
    assert set(d["masking_ablation"]["directions"]) == set(DIRECTIONS)


@pytest.mark.build
@pytest.mark.parametrize("fname", ["insights", "gazetteer"])
def test_no_long_strings(fname):
    d = _load(_need(DATA / f"{fname}.json"))
    long = [s[:60] for s in _strings(d) if len(s) > 200]
    assert not long, f"strings > 200 chars (raw review text?): {long[:3]}"


@pytest.mark.build
def test_no_review_sentences_in_public_data():
    sample = ROOT / "build" / "sample.json"
    if not sample.exists():
        pytest.skip("build/sample.json not present")
    reviews = _load(sample)["reviews"]
    sents = []
    for r in reviews:
        for field in ("positive_text", "negative_text"):
            sents += [s.strip() for s in re.split(r"(?<=[.!?])\s+", r.get(field, "")) if len(s.strip()) >= 25]
    if not sents:
        pytest.skip("no sentences >= 25 chars in sample")
    pick = random.Random(2026).sample(sents, min(200, len(sents)))
    blob = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in DATA.rglob("*") if p.is_file())
    leaked = [s for s in pick if s in blob]
    assert not leaked, f"{len(leaked)} review sentences found in web/public/data, e.g. {leaked[0]!r}"


@pytest.mark.build
def test_sample_json_validates(validator):
    p = ROOT / "build" / "sample.json"
    if not p.exists():
        pytest.skip("build/sample.json not present")
    errors = list(validator("sample").iter_errors(_load(p)))
    assert not errors, [e.message for e in errors[:3]]
