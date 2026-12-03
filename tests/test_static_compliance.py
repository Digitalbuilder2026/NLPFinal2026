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
# User-facing link/credit lists (shown to people as <a href>, never loaded). Repo-relative POSIX paths.
ALLOWED_URL_FILES = {"web/src/resources.js", "web/src/content/evaluation.js"}

FORBIDDEN_HOSTS = ["cdn.jsdelivr.net", "unpkg.com", "huggingface.co", "googleapis", "gstatic.com", "cdnjs", "fonts."]


def _text(p):
    return p.read_text(encoding="utf-8", errors="ignore")


def _rel(p):
    return p.relative_to(ROOT).as_posix()


def strip_comments(text, suffix):
    """Remove comments so that doc links in comments are not mistaken for runtime URLs.
    JS/MJS: // and /* */ (string/template-literal aware). CSS: /* */. HTML: <!-- -->. PY: # (string aware, single-line)."""
    if suffix in {".html"}:
        return re.sub(r"<!--.*?-->", "", text, flags=re.S)
    if suffix == ".css":
        return re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    if suffix not in {".js", ".mjs", ".py"}:
        return text
    py = suffix == ".py"
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in "\"'`":
            if py and text.startswith(c * 3, i):
                j = text.find(c * 3, i + 3)
                j = n if j < 0 else j + 3
            else:
                j = i + 1
                while j < n and text[j] != c and not (text[j] == "\n" and c != "`"):
                    j += 2 if text[j] == "\\" else 1
                j = min(j + 1, n)
            out.append(text[i:j])
            i = j
        elif py and c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif not py and text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
        elif not py and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _code(p):
    return strip_comments(_text(p), p.suffix)


def _web_files(pattern=None):
    files = [p for p in WEB_SRC_FILES if p.suffix in SRC_EXT]
    index = ROOT / "web" / "index.html"
    if index.exists():
        files.append(index)
    return [p for p in files if pattern is None or re.search(pattern, p.name)]


def _need_src():
    if not WEB_SRC.exists():
        pytest.skip("web/src not written yet")


def test_strip_comments_helper():
    js = 'const a = "https://x.test/a//b"; // see huggingface.co/docs\n/* unpkg.com */ const b = `//not a comment`;'
    out = strip_comments(js, ".js")
    assert "huggingface.co" not in out and "unpkg.com" not in out
    assert "https://x.test/a//b" in out and "//not a comment" in out
    assert "huggingface.co" not in strip_comments("<!-- huggingface.co --><p>x</p>", ".html")


def test_no_forbidden_hosts_in_web_src():
    # Comments are stripped; user-facing link lists are exempt by repo-relative path.
    # The runtime gate is the Playwright network audit (tests/e2e), not this grep.
    _need_src()
    bad = []
    for p in _web_files():
        if _rel(p) in ALLOWED_URL_FILES:
            continue
        t = _code(p)
        bad += [f"{_rel(p)}: {h}" for h in FORBIDDEN_HOSTS if h in t]
    assert not bad, bad


LOADING_TAG = re.compile(
    r"<(?:script|link|img|iframe|source|embed)\b[^>]*?\b(?:src|href|srcset)\s*=\s*[\"']\s*(?:https?:)?//", re.I | re.S)
OTHER_LOADS = re.compile(
    r"@import\s+(?:url\(\s*)?[\"']?(?:https?:)?//|url\(\s*[\"']?(?:https?:)?//"
    r"|fetch\(\s*[\"'`](?:https?:)?//|importScripts\(\s*[\"'`](?:https?:)?//|\bimport\s*\(\s*[\"'`]https?://"
    r"|\bfrom\s+[\"']https?://|new\s+(?:Shared)?Worker\(\s*[\"'`]https?://", re.I)


def test_no_http_urls_loaded_by_html_or_css():
    # Only *loading* constructs must be same-origin: <script|link|img|iframe|source|embed> with an absolute URL,
    # CSS @import/url(), fetch()/importScripts()/import(). Plain <a href="https://..."> links are user-facing and fine.
    _need_src()
    bad = []
    for p in _web_files():
        if p.suffix not in {".html", ".css", ".js", ".mjs"}:
            continue
        t = _code(p)
        bad += [f"{_rel(p)}: {m.group(0)[:80]}" for m in LOADING_TAG.finditer(t)]
        bad += [f"{_rel(p)}: {m.group(0)[:80]}" for m in OTHER_LOADS.finditer(t)]
    assert not bad, bad


def test_loading_pattern_self_check():
    assert LOADING_TAG.search('<script src="https://cdn.example/x.js"></script>')
    assert LOADING_TAG.search('<link rel="stylesheet" href="//fonts.example/css">')
    assert not LOADING_TAG.search('<a href="https://github.com/x/y" target="_blank">GitHub</a>')
    assert not LOADING_TAG.search('<script type="module" src="/src/main.js"></script>')


def test_allow_remote_models_never_true_and_set_false_in_worker():
    _need_src()
    for p in _web_files():
        assert not re.search(r"allowRemoteModels\s*=\s*true", _code(p)), p
    worker = WEB_SRC / "mt-worker.js"
    if not worker.exists():
        pytest.skip("web/src/mt-worker.js not written yet")
    assert re.search(r"allowRemoteModels\s*=\s*false", _code(worker))


def _wasm_path_literals(code):
    """Return the string literals assigned to ...wasmPaths (string form or {mjs, wasm} object form)."""
    m = re.search(r"wasmPaths\s*=\s*(\{.*?\}|[\"'][^\"']*[\"'])", code, re.S)
    assert m, "env.backends.onnx.wasm.wasmPaths is not assigned"
    return re.findall(r"[\"']([^\"']*)[\"']", m.group(1))


def test_local_model_path_and_wasm_paths():
    _need_src()
    worker = WEB_SRC / "mt-worker.js"
    if not worker.exists():
        pytest.skip("web/src/mt-worker.js not written yet")
    t = _code(worker)
    assert re.search(r"""localModelPath\s*=\s*["']/models/["']""", t)
    # doc 08 section 2 rule 8: "/ort/" or an object whose paths all start with /ort/ (plan amended after R8)
    paths = _wasm_path_literals(t)
    assert paths, "wasmPaths has no string paths"
    for path in paths:
        assert path.startswith("/ort/") and "://" not in path, f"wasmPaths entry not self-hosted: {path!r}"


def test_wasm_paths_helper_accepts_both_forms():
    assert _wasm_path_literals('env.x.wasmPaths = "/ort/";') == ["/ort/"]
    obj = 'env.x.wasmPaths = {\n mjs: "/ort/a.mjs",\n wasm: "/ort/a.wasm",\n};'
    assert _wasm_path_literals(obj) == ["/ort/a.mjs", "/ort/a.wasm"]
    assert not all(p.startswith("/ort/") for p in _wasm_path_literals('env.x.wasmPaths = "https://cdn.jsdelivr.net/";'))


def test_pyodide_index_url_is_self_hosted():
    _need_src()
    worker = WEB_SRC / "nlp-worker.js"
    if not worker.exists():
        pytest.skip("web/src/nlp-worker.js not written yet")
    t = _code(worker)
    m = re.search(r"""indexURL\s*:\s*(?:(["'])(?P<lit>[^"']*)\1|(?P<id>[A-Za-z_$][\w$]*))""", t)
    assert m, "loadPyodide({ indexURL: ... }) required"
    if m.group("lit") is not None:
        value = m.group("lit")
    else:
        c = re.search(r"""(?:const|let|var)\s+%s\s*=\s*(["'])([^"']*)\1""" % re.escape(m.group("id")), t)
        assert c, f"cannot resolve constant {m.group('id')} to a string literal"
        value = c.group(2)
    assert value == "/pyodide/", f"indexURL must be '/pyodide/', got {value!r}"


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
    # The secret must never reach the bundle: no HF_TOKEN reference in code, no hf_... token literal anywhere.
    # User-facing text files may mention the variable *name* (e.g. Resources note "Where HF_TOKEN lives").
    web = ROOT / "web"
    bad = []
    for p in list(web.glob("index.html")) + [f for f in WEB_SRC_FILES if f.is_file()]:
        t = _text(p)
        if re.search(r"\bhf_[A-Za-z0-9]{20,}", t):
            bad.append(f"{_rel(p)}: token literal")
        if "HF_TOKEN" in _code(p) and _rel(p) not in ALLOWED_URL_FILES:
            bad.append(_rel(p))
        if re.search(r"(?:process|import\.meta)\.env\.[A-Z_]*TOKEN", t):
            bad.append(f"{_rel(p)}: env token read")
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


TOKEN_LEAK = re.compile(
    r"print\(.*(?:\{[^}]*token[^}]*\}|os\.environ[^)]*TOKEN|getenv\([^)]*TOKEN)|print\(\s*(?:\w+,\s*)*(?:hf_)?token\s*[,)]", re.I)


def test_scripts_do_not_print_token():
    # Flag prints that output the token VALUE (variable/f-string interpolation or os.environ lookup),
    # not messages that merely mention the variable name, e.g. "HF_TOKEN not set -> skipped".
    bad = []
    for p in (ROOT / "scripts").rglob("*.py"):
        for i, line in enumerate(_text(p).splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            if TOKEN_LEAK.search(line) and "tokens" not in line.lower() and "token_" not in line:
                bad.append(f"{_rel(p)}:{i}")
    assert not bad, bad


def test_token_print_pattern_self_check():
    assert TOKEN_LEAK.search('print(f"auth {token}")') and TOKEN_LEAK.search("print(token)") and TOKEN_LEAK.search('print(os.environ["HF_TOKEN"])')
    assert not TOKEN_LEAK.search('print("[fetch_tatoeba] HF_TOKEN not set -> skipped")')
