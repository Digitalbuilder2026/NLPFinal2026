"""doc-07 / knowledge/orchestrator/03-compliance-checklist.md as code.
Static checks over web/src, netlify.toml, scripts. The runtime gate is tests/e2e network-audit.
(web/dist is deliberately NOT grepped: Transformers.js bundles huggingface.co/jsdelivr strings as unused defaults.)
"""
import re

import pytest

from conftest import ROOT

WEB_SRC = ROOT / "web" / "src"
WEB_SRC_FILES = [p for p in WEB_SRC.rglob("*") if p.is_file()] if WEB_SRC.exists() else []
SRC_EXT = {".js", ".mjs", ".html", ".css", ".py", ".json", ".svg"}
ALLOWED_URL_FILES = {"resources.js"}  # user-facing link list only

FORBIDDEN_HOSTS = ["cdn.jsdelivr.net", "unpkg.com", "huggingface.co", "googleapis", "gstatic.com", "cdnjs", "fonts."]


def _text(p):
    return p.read_text(encoding="utf-8", errors="ignore")


def _web_files(pattern=None):
    files = [p for p in WEB_SRC_FILES if p.suffix in SRC_EXT]
    index = ROOT / "web" / "index.html"
    if index.exists():
        files.append(index)
    return [p for p in files if pattern is None or re.search(pattern, p.name)]


def _need_src():
    if not WEB_SRC.exists():
        pytest.skip("web/src not written yet")


def test_no_forbidden_hosts_in_web_src():
    _need_src()
    bad = []
    for p in _web_files():
        if p.name in ALLOWED_URL_FILES:
            continue
        t = _text(p)
        bad += [f"{p.relative_to(ROOT)}: {h}" for h in FORBIDDEN_HOSTS if h in t]
    assert not bad, bad


def test_no_http_urls_loaded_by_html_or_css():
    # <script src>, <link href>, @import url(), fetch("http...") must be same-origin
    _need_src()
    pat = re.compile(r"""(?:src|href)\s*=\s*["']https?://|@import\s+url\(\s*["']?https?://|url\(\s*["']?https?://|fetch\(\s*["'`]https?://""")
    bad = []
    for p in _web_files():
        if p.name in ALLOWED_URL_FILES:
            continue
        if p.suffix in {".html", ".css", ".js", ".mjs"}:
            bad += [f"{p.relative_to(ROOT)}: {m.group(0)}" for m in pat.finditer(_text(p))]
    # <a href="https://..."> in page content is a user-facing link, not a load: ignore anchors.
    bad = [b for b in bad if not re.search(r"<a\s", b)]
    assert not bad, bad


def test_allow_remote_models_never_true_and_set_false_in_worker():
    _need_src()
    for p in _web_files():
        assert not re.search(r"allowRemoteModels\s*=\s*true", _text(p)), p
    worker = WEB_SRC / "mt-worker.js"
    if not worker.exists():
        pytest.skip("web/src/mt-worker.js not written yet")
    assert re.search(r"allowRemoteModels\s*=\s*false", _text(worker))


def test_local_model_path_and_wasm_paths():
    _need_src()
    worker = WEB_SRC / "mt-worker.js"
    if not worker.exists():
        pytest.skip("web/src/mt-worker.js not written yet")
    t = _text(worker)
    assert re.search(r"""localModelPath\s*=\s*["']/models/["']""", t)
    assert re.search(r"""wasmPaths\s*=\s*["']/ort/["']""", t)


def test_pyodide_index_url_is_self_hosted():
    _need_src()
    worker = WEB_SRC / "nlp-worker.js"
    if not worker.exists():
        pytest.skip("web/src/nlp-worker.js not written yet")
    t = _text(worker)
    assert re.search(r"""indexURL\s*:\s*["']/pyodide/["']""", t), "loadPyodide({indexURL: '/pyodide/'}) required"


def test_no_runtime_installs_in_web():
    _need_src()
    # Real calls only: prose like "never nltk.download()" (empty parens) in docstrings/comments is allowed.
    pats = [r"micropip\.install\s*\(\s*[^)\s]", r"nltk\.download\s*\(\s*[^)\s]", r"pip install", r"micropip\.install\s*$"]
    bad = []
    for p in _web_files():
        t = _text(p)
        for pat in pats:
            if re.search(pat, t, re.M):
                bad.append(f"{p.relative_to(ROOT)}: {pat}")
    assert not bad, bad


def test_no_hf_token_in_web():
    web = ROOT / "web"
    bad = []
    for p in list(web.glob("index.html")) + [f for f in WEB_SRC_FILES if f.is_file()]:
        if "HF_TOKEN" in _text(p):
            bad.append(str(p.relative_to(ROOT)))
    vite = web / "vite.config.js"
    if vite.exists() and "HF_TOKEN" in _text(vite):
        bad.append("web/vite.config.js")
    assert not bad, bad


def test_no_netlify_functions():
    assert not (ROOT / "netlify" / "functions").exists(), "netlify/functions must not exist (doc 07)"
    toml = ROOT / "netlify.toml"
    assert toml.exists()
    t = _text(toml)
    assert not re.search(r"^\s*\[+functions", t, re.M), "[functions] block not allowed"
    assert not re.search(r"^\s*\[+edge_functions", t, re.M), "[[edge_functions]] not allowed"
    assert "publish" in t and "web/dist" in t


def test_gitignore_covers_generated_dirs():
    gi = _text(ROOT / ".gitignore")
    for d in ["web/public/data", "web/public/models", "web/public/pyodide", "web/public/nltk_data",
              "web/public/ort", ".cache", "build", "web/dist", "node_modules", ".venv"]:
        assert d in gi, f".gitignore missing {d}"
    assert ".env" in gi


def test_scripts_do_not_print_token():
    bad = []
    for p in (ROOT / "scripts").rglob("*.py"):
        for i, line in enumerate(_text(p).splitlines(), 1):
            if re.search(r"print\(.*(HF_TOKEN|token)\b.*\)", line) and "token_" not in line and "tokens" not in line.lower():
                bad.append(f"{p.relative_to(ROOT)}:{i}")
    assert not bad, bad
