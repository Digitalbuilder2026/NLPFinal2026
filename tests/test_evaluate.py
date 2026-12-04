"""Tests for scripts/evaluate.py and scripts/eval/traveler_pairs.json (owner: evaluation-analyst).

The collaborating modules (scripts.nlp.nltk_part, scripts.mt.marian, scripts.mt.masking) are replaced
with small stubs through sys.modules, so these tests need no models, no network and no NLTK data.
Docs: https://docs.pytest.org/en/stable/how-to/monkeypatch.html
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import types
import unicodedata
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import evaluate  # noqa: E402
from scripts.common import DIRECTIONS  # noqa: E402

EXAMPLES = ROOT / "schemas" / "examples"
PAIRS = ROOT / "scripts" / "eval" / "traveler_pairs.json"


# --------------------------------------------------------------------------- stubs

def _pairs() -> list[dict]:
    return json.loads(PAIRS.read_text(encoding="utf-8"))["pairs"]


def make_marian_stub(calls: list) -> types.ModuleType:
    """Dictionary stub: known traveler/tatoeba sources -> reference; anything else -> identity."""
    table: dict[tuple[str, str], str] = {}
    for p in _pairs():
        for d in DIRECTIONS:
            s, t = d.split("-")
            table[(d, p[s])] = p[t]
    m = types.ModuleType("scripts.mt.marian")
    m.MODEL_IDS = {d: f"Helsinki-NLP/opus-mt-{d}" for d in DIRECTIONS}
    m.REVISIONS = {d: "stubsha" for d in DIRECTIONS}
    m.BROWSER_IDS = {d: f"Xenova/opus-mt-{d}" for d in DIRECTIONS}
    m.BROWSER_REVISIONS = {d: "stubsha" for d in DIRECTIONS}

    def translate(texts, direction, batch_size=16):
        calls.append((direction, list(texts)))
        return [table.get((direction, t), t) for t in texts]

    m.translate = translate
    m.model_label = lambda d: f"{m.MODEL_IDS[d]}@{m.REVISIONS[d]}"
    m.table = table
    return m


def make_masking_stub() -> types.ModuleType:
    """Minimal version of the section 2.1 interface as amended in W3c: longest match over ALL entries,
    case-insensitive; every span carries a "mask" flag (mask:false spans block shorter masked ones);
    mask() replaces only mask==True spans."""
    m = types.ModuleType("scripts.mt.masking")

    def find_entities(text, entries):
        found, taken = [], [False] * len(text)
        for e in sorted(entries, key=lambda e: -len(e["text"])):
            for mt in re.finditer(r"(?<!\w)" + re.escape(e["text"]) + r"(?!\w)", text, re.IGNORECASE):
                if not any(taken[mt.start():mt.end()]):
                    taken[mt.start():mt.end()] = [True] * (mt.end() - mt.start())
                    found.append({"text": mt.group(0), "label": e["label"], "start": mt.start(), "end": mt.end(),
                                  "mask": e.get("mask", True) is not False})
        return sorted(found, key=lambda f: f["start"])

    def mask(text, entries):
        out, mapping, pos = [], [], 0
        for i, f in enumerate(f for f in find_entities(text, entries) if f["mask"]):
            out.append(text[pos:f["start"]])
            out.append(f"XENT{i}X")
            mapping.append({"placeholder": f"XENT{i}X", "text": f["text"], "label": f["label"]})
            pos = f["end"]
        out.append(text[pos:])
        return "".join(out), mapping

    def unmask(text, mapping):
        ok = all(len(re.findall(rf"XENT\s*{i}\s*X", text, re.IGNORECASE)) == 1 for i in range(len(mapping)))
        for i, mp in enumerate(mapping):
            text = re.sub(rf"XENT\s*{i}\s*X", mp["text"], text, flags=re.IGNORECASE)
        return text, ok

    def translate_with_masking(texts, direction, entries, translate_fn):
        prepared = [mask(t, entries) for t in texts]
        raw = translate_fn([p[0] for p in prepared], direction)
        res = []
        for src, (masked, mapping), hyp in zip(texts, prepared, raw):
            out, ok = unmask(hyp, mapping) if mapping else (hyp, True)
            if not ok:
                out = translate_fn([src], direction)[0]
            res.append({"source": src, "masked": masked, "output": out, "fallback": not ok})
        return res

    m.find_entities, m.mask, m.unmask, m.translate_with_masking = find_entities, mask, unmask, translate_with_masking
    return m


POS_WORDS = {"amazing", "friendly", "great", "excellent", "beautiful", "perfect", "comfortable", "good", "free", "easy"}
NEG_WORDS = {"dirty", "rude", "noisy", "slow", "small", "expensive", "far", "no", "dropping"}


def make_nltk_stub() -> types.ModuleType:
    from nltk.translate.bleu_score import SmoothingFunction, corpus_bleu
    from nltk.translate.chrf_score import corpus_chrf

    m = types.ModuleType("scripts.nlp.nltk_part")
    m.VADER_POS, m.VADER_NEG = 0.05, -0.05

    def vader(text):
        words = re.findall(r"\w+", text.lower())
        score = sum(w in POS_WORDS for w in words) - sum(w in NEG_WORDS for w in words)
        c = max(-1.0, min(1.0, score / 3))
        return {"neg": 0.0, "neu": 1.0, "pos": 0.0, "compound": round(c, 3)}

    def vader_label(c):
        return "pos" if c >= 0.05 else ("neg" if c <= -0.05 else "neu")

    def toks(s):
        return re.findall(r"\w+|[^\w\s]", s.lower())

    def corpus_bleu_score(hyps, refs, lang):
        if not hyps:
            return 0.0
        r = [[toks(x)] for x in refs]
        return round(100 * corpus_bleu(r, [toks(h) for h in hyps], smoothing_function=SmoothingFunction().method1), 1)

    def corpus_chrf_score(hyps, refs, lang):
        return round(100 * corpus_chrf(list(refs), list(hyps)), 1) if hyps else 0.0

    m.vader, m.vader_label = vader, vader_label
    m.corpus_bleu_score, m.corpus_chrf_score = corpus_bleu_score, corpus_chrf_score
    return m


@pytest.fixture
def stubs(monkeypatch):
    calls: list = []
    marian = make_marian_stub(calls)
    monkeypatch.setitem(sys.modules, "scripts.mt.marian", marian)
    monkeypatch.setitem(sys.modules, "scripts.mt.masking", make_masking_stub())
    monkeypatch.setitem(sys.modules, "scripts.nlp.nltk_part", make_nltk_stub())
    monkeypatch.setenv("COMMIT_REF", "testcommit")
    return types.SimpleNamespace(marian=marian, calls=calls)


@pytest.fixture
def workdir(tmp_path):
    shutil.copy(EXAMPLES / "sample.example.json", tmp_path / "sample.json")
    shutil.copy(EXAMPLES / "gazetteer.example.json", tmp_path / "gazetteer.json")
    (tmp_path / "tatoeba_pairs.json").write_text(json.dumps(
        {"version": "1.0.0", "generated_at": "2026-12-03T00:00:00Z", "skipped": True,
         "reason": "HF_TOKEN not set", "source": {}, "pairs": {}}), encoding="utf-8")
    return tmp_path


def run(workdir: Path, *extra: str) -> int:
    return evaluate.main([
        "--pairs", str(PAIRS), "--sample", str(workdir / "sample.json"),
        "--gazetteer", str(workdir / "gazetteer.json"), "--tatoeba", str(workdir / "tatoeba_pairs.json"),
        "--out", str(workdir / "out" / "eval.json"), "--stamp-dir", str(workdir / "stamp"),
        "--seed", "2026", *extra])


def load_out(workdir: Path) -> dict:
    return json.loads((workdir / "out" / "eval.json").read_text(encoding="utf-8"))


def assert_valid(doc: dict, validator) -> None:
    errors = sorted(validator("eval").iter_errors(doc), key=lambda e: list(e.path))
    assert not errors, [f"{list(e.path)}: {e.message}" for e in errors[:5]]


def assert_confusion_sums(doc: dict) -> None:
    for level in ("segment_level", "review_level"):
        block = doc["vader"][level]
        assert sum(map(sum, block["confusion"])) == block["n"], level
        assert sum(v["support"] for v in block["per_label"].values()) == block["n"], level
        assert len(block["confusion"]) == len(block["labels"])


# --------------------------------------------------------------------------- end-to-end paths

def test_no_token_path(stubs, workdir, validator):
    assert run(workdir, "--force", "--max-pairs", "200") == 0
    doc = load_out(workdir)
    assert_valid(doc, validator)
    assert_confusion_sums(doc)
    n_pairs = len(_pairs())
    assert doc["bleu"]["test_set"] == "traveler_pairs"
    assert doc["notes"][0] == f"HF_TOKEN not set: Tatoeba skipped; BLEU on {n_pairs} hand-written traveler pairs."
    for d in DIRECTIONS:
        row = doc["bleu"]["directions"][d]
        assert row["test_set"] == "traveler_pairs" and row["n"] == n_pairs
        assert row["bleu"] == 100.0          # dictionary stub returns the references
        assert row["traveler_bleu"] is None
    assert doc["git_commit"] == "testcommit"
    assert doc["models"]["en-es"] == {"build": "Helsinki-NLP/opus-mt-en-es@stubsha",
                                      "browser": "Xenova/opus-mt-en-es@stubsha q8"}
    seg = doc["vader"]["segment_level"]
    assert seg["labels"] == ["neg", "pos"] and seg["n"] % 2 == 0
    assert "0.05" in seg["rule"]
    assert doc["vader"]["review_level"]["n"] == 12   # all reviews of the example sample
    assert doc["vader"]["review_level"]["score_bands"] == {"neg_below": 6.0, "pos_at_or_above": 8.5}


def test_with_tatoeba_path(stubs, workdir, validator):
    tat = {lang: [{"id": f"{lang}{i}", "en": f"Hello number {i}.", "tgt": f"{lang} hola {i}."} for i in range(5)]
           for lang in ("es", "it", "fr")}
    (workdir / "tatoeba_pairs.json").write_text(json.dumps(
        {"version": "1.0.0", "generated_at": "2026-12-03T00:00:00Z", "skipped": False, "reason": None,
         "source": {}, "pairs": tat}), encoding="utf-8")
    assert run(workdir, "--force") == 0
    doc = load_out(workdir)
    assert_valid(doc, validator)
    assert_confusion_sums(doc)
    assert doc["bleu"]["test_set"] == "tatoeba+traveler_pairs"
    for d in DIRECTIONS:
        row = doc["bleu"]["directions"][d]
        assert row["test_set"] == "tatoeba" and row["n"] == 5
        assert row["traveler_bleu"] == 100.0
    assert any("Tatoeba" in n and "optimistic" in n for n in doc["notes"])
    assert not any(n.startswith("HF_TOKEN not set") for n in doc["notes"])
    # X->EN reuses the pairs reversed: es-en must have been asked to translate the Spanish side
    es_en_inputs = [t for d, texts in stubs.calls if d == "es-en" for t in texts]
    assert "es hola 0." in es_en_inputs


def test_missing_tatoeba_file_falls_back(stubs, workdir, validator):
    (workdir / "tatoeba_pairs.json").unlink()
    assert run(workdir, "--force") == 0
    doc = load_out(workdir)
    assert_valid(doc, validator)
    assert doc["bleu"]["test_set"] == "traveler_pairs"
    assert "not found" in doc["notes"][0]


def test_ablation_and_coverage(stubs, workdir, validator):
    assert run(workdir, "--force") == 0
    doc = load_out(workdir)
    abl = doc["masking_ablation"]
    n_ent_pairs = sum(1 for p in _pairs() if p["entities"]["en"])
    assert abl["n_sentences"] == n_ent_pairs
    for d in DIRECTIONS:
        row = abl["directions"][d]
        assert row["n"] == n_ent_pairs
        tgt = d.split("-")[1]
        assert row["n_entities"] == sum(len(p["entities"][tgt]) for p in _pairs())
        # identity on masked inputs keeps every placeholder exactly once
        assert row["placeholder_survival"] == 1.0
        assert row["fallback_rate"] == 0.0
        assert row["entity_preservation_unmasked"] == 1.0   # stub output == reference
    # With masking, en-es copies "Eiffel Tower" (gazetteer) instead of "Torre Eiffel" -> an example
    assert len(abl["examples"]) <= 12
    srcs = [e["source"] for e in abl["examples"]]
    assert "How do I get to the Eiffel Tower?" in srcs
    assert abl["directions"]["en-es"]["entity_preservation_masked"] < 1.0
    cov = doc["gazetteer_coverage"]
    assert cov["test_mentions"] == sum(len(p["entities"]["en"]) for p in _pairs())
    assert cov["n_entries"] == 17 and cov["by_label"]["LANDMARK"] == 7
    assert 0 < cov["recall_ner_only"] < cov["recall_with_ruler"] < 1


def test_no_review_text_in_output(stubs, workdir):
    assert run(workdir, "--force") == 0
    out = (workdir / "out" / "eval.json").read_text(encoding="utf-8")
    sample = json.loads((workdir / "sample.json").read_text(encoding="utf-8"))
    for r in sample["reviews"]:
        for field in ("positive_text", "negative_text"):
            if len(r[field]) > 15:
                assert r[field] not in out


def test_cap_and_stamp_skip(stubs, workdir, capsys):
    assert run(workdir, "--force", "--max-pairs", "5") == 0
    doc = load_out(workdir)
    assert all(doc["bleu"]["directions"][d]["n"] == 5 for d in DIRECTIONS)
    assert doc["masking_ablation"]["n_sentences"] == 5
    first = (workdir / "out" / "eval.json").read_bytes()
    capsys.readouterr()
    assert run(workdir, "--max-pairs", "5") == 0
    assert "up to date" in capsys.readouterr().out
    assert (workdir / "out" / "eval.json").read_bytes() == first
    # a changed parameter invalidates the stamp
    assert run(workdir, "--max-pairs", "6") == 0
    assert load_out(workdir)["bleu"]["directions"]["en-es"]["n"] == 6


def _rewrite_with_new_timestamp(path: Path, stamp: str) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["generated_at"] = stamp
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")   # different bytes, same data


def test_stamp_ignores_regenerated_timestamps(stubs, workdir, capsys):
    """W3a open issue: fetch_tatoeba / build_nlp rewrite unchanged data with a new generated_at."""
    assert run(workdir, "--max-pairs", "5") == 0
    first = (workdir / "out" / "eval.json").read_bytes()
    for name in ("tatoeba_pairs.json", "gazetteer.json", "sample.json"):
        _rewrite_with_new_timestamp(workdir / name, "2030-01-01T00:00:00Z")
    capsys.readouterr()
    assert run(workdir, "--max-pairs", "5") == 0
    assert "up to date" in capsys.readouterr().out
    assert (workdir / "out" / "eval.json").read_bytes() == first


def test_stamp_reruns_when_input_content_changes(stubs, workdir, capsys):
    assert run(workdir, "--max-pairs", "5") == 0
    gz = json.loads((workdir / "gazetteer.json").read_text(encoding="utf-8"))
    gz["entries"] = gz["entries"][:-1]
    (workdir / "gazetteer.json").write_text(json.dumps(gz), encoding="utf-8")
    capsys.readouterr()
    assert run(workdir, "--max-pairs", "5") == 0
    out = capsys.readouterr().out
    assert "up to date" not in out and "wrote" in out
    # a deleted output also forces a rerun even with a matching stamp
    (workdir / "out" / "eval.json").unlink()
    assert run(workdir, "--max-pairs", "5") == 0
    assert (workdir / "out" / "eval.json").exists()


def test_input_fingerprint(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text('{"version":"1.0.0","generated_at":"2026-01-01T00:00:00Z","x":[1,2]}', encoding="utf-8")
    b.write_text('{\n "x": [1, 2], "generated_at": "2027-05-05T00:00:00Z", "version": "1.0.0"}', encoding="utf-8")
    assert evaluate.input_fingerprint(a) == evaluate.input_fingerprint(b)
    b.write_text('{"version":"1.0.0","x":[1,3]}', encoding="utf-8")
    assert evaluate.input_fingerprint(a) != evaluate.input_fingerprint(b)
    assert evaluate.input_fingerprint(tmp_path / "missing.json") == b"<missing>"


def test_partial_masks_and_comments(stubs):
    masking = sys.modules["scripts.mt.masking"]
    entries = [{"text": "Park Güell", "label": "LANDMARK", "mask": False},
               {"text": "Güell", "label": "LANDMARK", "mask": True},
               {"text": "Louvre", "label": "LANDMARK", "mask": True}]
    src = "Two tickets for Park Güell, please."
    # W3c rule: the mask:false "Park Güell" wins the span and blocks the nested masked "Güell", and a
    # highlight-only span is not a mask, so nothing is reported.
    assert evaluate.partial_masks(src, ["Park Güell"], masking, entries) == []
    # Without a full-name entry the nested masked entry still matches and is reported as partial.
    assert evaluate.partial_masks(src, ["Park Güell"], masking, entries[1:]) == [("Park Güell", "Güell", "partial")]
    assert evaluate.partial_masks("Where is the Louvre?", ["Louvre"], masking, entries) == []
    wide = [{"text": "il Duomo", "label": "LANDMARK", "mask": True}]
    assert evaluate.partial_masks("Dov'è il Duomo?", ["Duomo"], masking, wide) == [("Duomo", "il Duomo", "wider")]
    # A wider highlight-only span (mask:false) is not a wide mask.
    wide_hl = [{"text": "il Duomo", "label": "LANDMARK", "mask": False}]
    assert evaluate.partial_masks("Dov'è il Duomo?", ["Duomo"], masking, wide_hl) == []
    c = evaluate._comment(["Duomo"], ["Duomo"], "the cathedral", "il Duomo", False, [("Duomo", "il Duomo", "wider")])
    assert c.startswith("The masked span included extra words")
    c = evaluate._comment(["Park Güell"], ["Park Güell"], "para Park Güell", "para el Parque Güell", False,
                          [("Park Güell", "Güell", "partial")])
    assert c.startswith("Only part of the name was masked") and "'Güell' inside 'Park Güell'" in c
    # lost without copying the source form is not called "copied the source form"
    c = evaluate._comment(["Museo de Orsay"], ["Musée d'Orsay"], "el Museo de Orsay", "el museo Orsay", False, [])
    assert c.startswith("The expected name was lost")
    c = evaluate._comment(["Torre Eiffel"], ["Eiffel Tower"], "la Torre Eiffel", "la Eiffel Tower", False, [])
    assert c.startswith("Masking copied the source form")


def test_missing_sample_fails(stubs, workdir):
    (workdir / "sample.json").unlink()
    assert run(workdir, "--force") == 1


# --------------------------------------------------------------------------- unit helpers

def test_contains_entity_word_boundaries():
    assert evaluate.contains_entity("Un hotel NH cerca de la estación", "NH")
    assert not evaluate.contains_entity("Enhance the room", "NH")
    assert evaluate.contains_entity("Combien coûte le musée d’Orsay ?", "musée d'Orsay")
    assert evaluate.contains_entity("CÓMO LLEGO A LA TORRE EIFFEL", "Torre Eiffel")


def test_placeholder_counts():
    assert evaluate.placeholder_counts("Go to XENT0X and XENT1X", "Vaya a XENT0X y xent 1 x") == (2, 2)
    assert evaluate.placeholder_counts("Go to XENT0X and XENT1X", "Vaya a XENT0X y XENT0X") == (2, 0)
    assert evaluate.placeholder_counts("No entity", "Ninguna") == (0, 0)


def test_classification_block_empty_and_basic():
    b = evaluate.classification_block([], [], ["neg", "pos"], "r")
    assert b["n"] == 0 and b["confusion"] == [[0, 0], [0, 0]]
    b = evaluate.classification_block(["pos", "neg", "pos"], ["pos", "pos", "pos"], ["neg", "pos"], "r")
    assert b["confusion"] == [[0, 1], [0, 2]] and b["accuracy"] == 0.667
    assert b["per_label"]["neg"]["support"] == 1


def test_cap_items_deterministic():
    items = list(range(100))
    a = evaluate.cap_items(items, 10, 2026)
    assert a == evaluate.cap_items(items, 10, 2026) and a == sorted(a) and len(a) == 10
    assert evaluate.cap_items(items, 0, 1) == items


# --------------------------------------------------------------------------- the traveler test set

def test_traveler_pairs_contract():
    doc = json.loads(PAIRS.read_text(encoding="utf-8"))
    assert doc["version"] == "1.0.0" and doc["note"]
    pairs = doc["pairs"]
    assert len(pairs) >= 60
    assert len({p["id"] for p in pairs}) == len(pairs)
    with_ent = [p for p in pairs if p["entities"]["en"]]
    assert len(with_ent) >= 45
    assert sum(len(p["entities"]["en"]) for p in pairs) >= 60
    for p in pairs:
        assert re.fullmatch(r"t\d{3}", p["id"])
        assert set(p["entities"]) == {"en", "es", "it", "fr"}
        n = len(p["entities"]["en"])
        for lang in ("en", "es", "it", "fr"):
            text = p[lang]
            assert text == unicodedata.normalize("NFC", text), (p["id"], lang)
            assert text == text.strip() and "  " not in text
            assert len(p["entities"][lang]) == n, (p["id"], lang)
            for e in p["entities"][lang]:
                assert evaluate.contains_entity(text, e), (p["id"], lang, e)
        if p["en"].endswith("?"):
            assert "¿" in p["es"], p["id"]                     # Spanish opening question mark
            assert p["fr"].endswith(" ?"), p["id"]             # French space before ?
        assert "!" not in p["fr"] or " !" in p["fr"]


# Descriptive names that R4 #2 / #1 turn (or may turn) into mask:false. The ablation must still have
# >= 50 sentences per SOURCE language with a masked hit even if every one of these is highlight-only.
DESCRIPTIVE = {x.casefold() for x in (
    "Eiffel Tower", "Torre Eiffel", "Tour Eiffel", "La Tour Eiffel", "Gothic Quarter", "Barrio Gótico",
    "Latin Quarter", "Quartier Latin", "Arc de Triomphe", "Arco del Triunfo", "Arco di Trionfo",
    "The Last Supper", "Last Supper", "Il Cenacolo", "Malpensa Airport", "Linate Airport", "Orly Airport",
    "Charles de Gaulle Airport", "Aeroporto di Malpensa", "Aeroporto di Linate", "Aéroport d'Orly",
    "Brera district", "Musée d'Orsay", "Museo d'Orsay", "Piazza del Duomo", "Duomo", "Il Duomo", "La Scala",
    "Teatro alla Scala", "Galleria Vittorio Emanuele II", "Castello Sforzesco", "Milano Centrale",
    "Gare de Lyon", "Gare du Nord", "Gare Montparnasse", "Barcelona Sants", "Seine", "Champs-Élysées",
    "Plaça Catalunya", "Casa Batlló", "Park Güell", "Porta Venezia", "RER", "Notre-Dame", "Sacré-Cœur")}


def test_traveler_pairs_masked_hits_per_source_language():
    """R4: >= 50 sentences per source language contain a MASKED gazetteer hit (EntityRuler patterns,
    pessimistic: descriptive names forced to mask:false)."""
    masking = pytest.importorskip("scripts.mt.masking")
    patterns = json.loads((ROOT / "scripts" / "nlp" / "entity_patterns.json").read_text(encoding="utf-8"))
    entries = [{"text": p["pattern"], "label": p["label"], "city": p.get("city"),
                "mask": bool(p.get("mask")) and p["pattern"].casefold() not in DESCRIPTIVE}
               for p in patterns["patterns"]]
    entries.extend({"text": t, "label": "HOTEL", "city": c, "mask": True} for t, c in (
        ("Hotel Arts Barcelona", "Barcelona"), ("Hilton Milan", "Milan"),
        ("Hotel Principe di Savoia", "Milan")))
    for lang in ("en", "es", "it", "fr"):
        hits = [p["id"] for p in _pairs() if masking.find_entities(p[lang], entries)]
        assert len(hits) >= 50, (lang, len(hits))


# --------------------------------------------------------------------------- Evaluation page copy

def test_evaluation_content_module():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    path = ROOT / "web" / "src" / "content" / "evaluation.js"
    script = (
        f"const m = await import({json.dumps(path.as_uri())});"
        "console.log(JSON.stringify({method: m.method, limitations: m.limitations, credits: m.credits}));"
    )
    out = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True,
                         check=True, timeout=30)
    data = json.loads(out.stdout)
    assert len(data["method"]) >= 4 and len(data["limitations"]) >= 5
    names = " ".join(c["name"] for c in data["credits"])
    for needed in ("NLTK", "spaCy", "en_core_web_sm", "es_core_news_sm", "it_core_news_sm", "fr_core_news_sm",
                   "OPUS-MT", "Xenova", "Transformers.js", "ONNX Runtime", "Pyodide", "Vite", "515K",
                   "Tatoeba", "scikit-learn", "pandas"):
        assert needed in names, needed
    for c in data["credits"]:
        assert set(c) >= {"name", "role", "license", "url"}
        assert c["url"].startswith("https://")
    text = json.dumps(data)
    assert not re.search(r"\d+\.\d+\s*(BLEU|%)", text), "numbers must come from eval.json, not the copy"
