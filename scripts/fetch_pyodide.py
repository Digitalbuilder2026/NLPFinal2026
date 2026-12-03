"""Build step: self-host Pyodide (no CDN). Owner: pyodide-engineer.

Run from the repo root:  .venv/bin/python -m scripts.fetch_pyodide [--force]

Downloads the official release tarball from GitHub (build time only), caches it in .cache/pyodide/, and extracts
only what the browser needs into web/public/pyodide/ (git-ignored):
  pyodide.mjs, pyodide.asm.mjs, pyodide.asm.wasm, python_stdlib.zip, pyodide-lock.json
  + wheels for `nltk` and its transitive dependencies resolved from pyodide-lock.json.
Docs: https://pyodide.org/en/stable/usage/downloading-and-deploying.html
      https://pyodide.org/en/stable/usage/loading-packages.html
Releases: https://github.com/pyodide/pyodide/releases  (314.0.8 checked 2026-12-03; nltk is in its lock file)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tarfile
import time
import urllib.request
from pathlib import Path

from scripts.common import CACHE_DIR, CONTRACT_VERSION, ROOT, now_iso, write_json

PYODIDE_VERSION = "314.0.8"  # single place to bump; the runtime uses indexURL "/pyodide/" (unversioned, build-owned)
TARBALL = f"pyodide-{PYODIDE_VERSION}.tar.bz2"
URL = f"https://github.com/pyodide/pyodide/releases/download/{PYODIDE_VERSION}/{TARBALL}"
# GitHub publishes no checksum file for this release; this is the sha256 of the tarball observed on 2026-12-03.
# Wheels are additionally verified against the sha256 values inside pyodide-lock.json.
TARBALL_SHA256 = "ce4ac9b450c22b1cee278ddda7c12ee5b83acb1f967d0675fff189be6739e574"
PACKAGES = ["nltk"]  # packages the app loads with pyodide.loadPackage()
CORE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]

PY_CACHE = CACHE_DIR / "pyodide"
OUT_DIR = ROOT / "web" / "public" / "pyodide"
MANIFEST = OUT_DIR / "manifest.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_wheels(lock: dict, names: list[str]) -> list[dict]:
    """Transitive closure over lock['packages'][name]['depends'] (what loadPackage would fetch)."""
    pk = lock["packages"]
    seen: dict[str, dict] = {}
    stack = list(names)
    while stack:
        n = stack.pop()
        n = n.lower().replace("_", "-")
        if n in seen:
            continue
        if n not in pk:
            raise KeyError(f"package {n!r} is not in pyodide-lock.json for Pyodide {PYODIDE_VERSION}")
        seen[n] = pk[n]
        stack.extend(pk[n].get("depends", []))
    return [seen[k] for k in sorted(seen)]


def download_tarball() -> Path:
    PY_CACHE.mkdir(parents=True, exist_ok=True)
    dest = PY_CACHE / TARBALL
    if dest.exists() and sha256_file(dest) == TARBALL_SHA256:
        print(f"[fetch_pyodide] using cached {dest.relative_to(ROOT)}")
        return dest
    part = dest.with_suffix(".part")
    attempts = int(os.environ.get("PYODIDE_DOWNLOAD_RETRIES", "3"))
    for attempt in range(1, attempts + 1):
        print(f"[fetch_pyodide] downloading {URL} (~337 MB), attempt {attempt}/{attempts}")
        try:
            with urllib.request.urlopen(URL, timeout=120) as r, part.open("wb") as f:  # honours HTTPS_PROXY / SSL_CERT_FILE
                shutil.copyfileobj(r, f, 1 << 20)
            got = sha256_file(part)
            if got != TARBALL_SHA256:
                raise OSError(f"sha256 mismatch for {TARBALL}: expected {TARBALL_SHA256}, got {got}")
            break
        except OSError as e:  # URLError, timeouts, resets, truncated reads and checksum mismatch are all OSError
            part.unlink(missing_ok=True)
            if attempt == attempts:
                raise RuntimeError(f"could not download {URL} after {attempts} attempts: {e}") from e
            wait = 5 * 2 ** (attempt - 1)
            print(f"[fetch_pyodide] failed ({e}); retrying in {wait}s")
            time.sleep(wait)
    part.replace(dest)
    return dest


def _current() -> bool:
    """True when web/public/pyodide already holds this version with all files at the recorded sizes."""
    try:
        m = json.loads(MANIFEST.read_text())
    except (OSError, ValueError):
        return False
    if m.get("pyodide_version") != PYODIDE_VERSION or m.get("packages") != PACKAGES:
        return False
    return all((OUT_DIR / f["name"]).is_file() and (OUT_DIR / f["name"]).stat().st_size == f["bytes"]
               for f in m["files"])


def extract(tarball: Path) -> list[dict]:
    tmp = OUT_DIR.with_name("pyodide.tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    # One streaming pass: pyodide-lock.json precedes the wheels in the tarball, so once it is read we know which
    # wheels to keep. If the order ever changes, a second pass picks up the leftovers.
    wanted = set(CORE_FILES)
    lock = None
    wheels: list[dict] = []
    for _pass in range(2):
        with tarfile.open(tarball, "r|bz2") as tf:
            for m in tf:
                name = m.name.removeprefix("./")
                if not name.startswith("pyodide/") or name.count("/") != 1 or not m.isfile():
                    continue
                base = name.split("/", 1)[1]
                if base not in wanted:
                    continue
                src = tf.extractfile(m)
                assert src is not None
                with (tmp / base).open("wb") as out:
                    shutil.copyfileobj(src, out, 1 << 20)
                wanted.discard(base)
                if base == "pyodide-lock.json" and lock is None:
                    lock = json.loads((tmp / base).read_text())
                    wheels = resolve_wheels(lock, PACKAGES)
                    wanted |= {w["file_name"] for w in wheels}
        if not wanted:
            break
    if wanted:
        raise RuntimeError(f"missing from tarball: {sorted(wanted)}")
    files = []
    for w in wheels:  # integrity: lock sha256 for every wheel
        got = sha256_file(tmp / w["file_name"])
        if got != w["sha256"]:
            raise RuntimeError(f"sha256 mismatch for {w['file_name']}: lock {w['sha256']}, got {got}")
    for name in sorted(CORE_FILES + [w["file_name"] for w in wheels]):
        files.append({"name": name, "bytes": (tmp / name).stat().st_size})
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    tmp.rename(OUT_DIR)
    return files


def main() -> None:
    ap = argparse.ArgumentParser(description="Self-host Pyodide under web/public/pyodide")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    t0 = time.perf_counter()
    if not args.force and _current():
        print(f"[fetch_pyodide] web/public/pyodide is current (Pyodide {PYODIDE_VERSION}); nothing to do")
    else:
        files = extract(download_tarball())
        write_json(MANIFEST, {
            "version": CONTRACT_VERSION, "generated_at": now_iso(), "pyodide_version": PYODIDE_VERSION,
            "packages": PACKAGES, "files": files,
        })
    m = json.loads(MANIFEST.read_text())
    total = 0
    for f in m["files"]:
        total += f["bytes"]
        print(f"  {f['bytes'] / 1e6:8.2f} MB  {f['name']}")
    print(f"[fetch_pyodide] total {total / 1e6:.2f} MB in {len(m['files'])} files")
    print(f"[fetch_pyodide] done in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
