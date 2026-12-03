"""Build step: download NLTK data (build time only) and package the runtime subset for Pyodide.

Owner: pyodide-engineer. Run from the repo root:  .venv/bin/python -m scripts.fetch_nltk_data [--force]

Outputs (git-ignored):
  .cache/nltk_data/                         full downloads (cached between builds)
  web/public/nltk_data/nltk_data.zip        only what the browser needs, deterministic bytes
  web/public/nltk_data/manifest.json        {"version","generated_at","files":[...],"bytes":n}

The browser unpacks the zip into the Pyodide FS with pyodide.unpackArchive(buf, "zip", {extractDir: "/nltk_data"})
https://pyodide.org/en/stable/usage/api/js-api.html#pyodide.unpackArchive
NLTK data layout / downloader: https://www.nltk.org/data.html
"""
from __future__ import annotations

import argparse
import os
import time
import zipfile
from pathlib import Path

from scripts.common import CACHE_DIR, CONTRACT_VERSION, ROOT, Timer, now_iso, write_json

NLTK_PACKAGES = ["punkt_tab", "stopwords", "vader_lexicon"]
RUNTIME_LANGS = ["english", "spanish", "italian", "french"]
# NLTK_DATA may be a os.pathsep-separated search path (https://www.nltk.org/data.html); we download into the first entry.
NLTK_DIR = Path((os.environ.get("NLTK_DATA") or str(CACHE_DIR / "nltk_data")).split(os.pathsep)[0])
OUT_DIR = ROOT / "web" / "public" / "nltk_data"
ZIP_PATH = OUT_DIR / "nltk_data.zip"
MANIFEST_PATH = OUT_DIR / "manifest.json"

# Presence checks (paths relative to the nltk_data root) used to skip downloads.
_PRESENT = {
    "punkt_tab": [f"tokenizers/punkt_tab/{lang}" for lang in RUNTIME_LANGS],
    "stopwords": [f"corpora/stopwords/{lang}" for lang in RUNTIME_LANGS],
    "vader_lexicon": ["sentiment/vader_lexicon.zip"],
}
_FIXED_TIME = (2026, 1, 1, 0, 0, 0)  # constant so identical input => identical bytes (valid long-lived cache)


def _is_present(pkg: str) -> bool:
    return all((NLTK_DIR / rel).exists() for rel in _PRESENT[pkg])


def _proxy_env() -> None:
    """NLTK >= 3.10 refuses proxied urlopen (SSRF guard) and its CLI downloader then prompts (EOFError).
    Only when HTTPS_PROXY is set (sandbox), opt in explicitly and trust the sandbox CA bundle.
    On Netlify there is no proxy, so nothing is changed there."""
    if not (os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")):
        return
    os.environ.setdefault("NLTK_ALLOW_PROXIED_URLOPEN", "1")
    ca = Path("/root/.ccr/ca-bundle.crt")
    if "SSL_CERT_FILE" not in os.environ and ca.exists():
        os.environ["SSL_CERT_FILE"] = str(ca)


def download_missing(force: bool = False) -> list[str]:
    """Download only the packages that are not already in NLTK_DIR. Returns the packages downloaded."""
    todo = [p for p in NLTK_PACKAGES if force or not _is_present(p)]
    if not todo:
        return []
    _proxy_env()
    import nltk  # lazy: only needed when something is missing

    NLTK_DIR.mkdir(parents=True, exist_ok=True)
    for pkg in todo:
        print(f"[fetch_nltk_data] downloading {pkg} -> {NLTK_DIR}")
        ok = nltk.download(pkg, download_dir=str(NLTK_DIR), quiet=True, raise_on_error=True, force=force)
        if not ok or not _is_present(pkg):
            raise RuntimeError(f"nltk.download({pkg!r}) did not produce the expected files in {NLTK_DIR}")
    return todo


def collect_files() -> list[tuple[str, Path]]:
    """(archive name, source file) pairs for the runtime subset, sorted."""
    items: list[tuple[str, Path]] = []
    for lang in RUNTIME_LANGS:
        d = NLTK_DIR / "tokenizers" / "punkt_tab" / lang
        items += [(f"tokenizers/punkt_tab/{lang}/{p.name}", p) for p in d.iterdir() if p.is_file()]
        sw = NLTK_DIR / "corpora" / "stopwords" / lang
        items.append((f"corpora/stopwords/{lang}", sw))
    items.append(("sentiment/vader_lexicon.zip", NLTK_DIR / "sentiment" / "vader_lexicon.zip"))
    return sorted(items, key=lambda t: t[0])


def build_zip_bytes(items: list[tuple[str, Path]]) -> bytes:
    import io

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, src in items:
            zi = zipfile.ZipInfo(name, date_time=_FIXED_TIME)
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            # the vader zip is already compressed; deflating it again gains nothing
            zi.compress_type = zipfile.ZIP_STORED if name.endswith(".zip") else zipfile.ZIP_DEFLATED
            zf.writestr(zi, src.read_bytes(), compresslevel=None if name.endswith(".zip") else 9)
    return buf.getvalue()


def package(force: bool = False) -> dict:
    items = collect_files()
    data = build_zip_bytes(items)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    changed = force or not ZIP_PATH.exists() or ZIP_PATH.read_bytes() != data
    if changed:
        ZIP_PATH.write_bytes(data)
    manifest = {
        "version": CONTRACT_VERSION,
        "generated_at": now_iso(),
        "files": [n for n, _ in items],
        "bytes": len(data),
    }
    if changed or not MANIFEST_PATH.exists():
        write_json(MANIFEST_PATH, manifest)
    print(f"[fetch_nltk_data] {ZIP_PATH.relative_to(ROOT)}: {len(items)} files, {len(data) / 1024:.0f} KiB"
          f"{' (rewritten)' if changed else ' (unchanged)'}")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="re-download and rewrite outputs")
    args = ap.parse_args()
    t0 = time.perf_counter()
    downloaded = download_missing(args.force)
    if not downloaded:
        print("[fetch_nltk_data] nltk_data already present, no download")
    with Timer("fetch_nltk_data.package"):
        package(args.force)
    print(f"[fetch_nltk_data] done in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
