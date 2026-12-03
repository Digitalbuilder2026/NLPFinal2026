"""Shared helpers for all build scripts (owner: netlify-build-engineer).

Interface fixed by docs/08-build-plan.md section 2.1.
Run scripts from the repo root as modules: ``.venv/bin/python -m scripts.<module>``.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache"
BUILD_DIR = ROOT / "build"
DATA_OUT = ROOT / "web" / "public" / "data"
SCHEMAS_DIR = ROOT / "schemas"
CONTRACT_VERSION = "1.0.0"

CITIES = ["Barcelona", "Milan", "Paris"]
LANGS = ["en", "es", "it", "fr"]
DIRECTIONS = ["en-es", "es-en", "en-it", "it-en", "en-fr", "fr-en"]

# Defaults only if unset (the Netlify UI or a developer may override).
# HF_HOME: https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables
# NLTK_DATA: https://www.nltk.org/data.html
os.environ.setdefault("HF_HOME", str(CACHE_DIR / "huggingface"))
os.environ.setdefault("NLTK_DATA", str(CACHE_DIR / "nltk_data"))


def _prepend_nltk_path() -> None:
    """Put NLTK_DATA first in nltk.data.path (lazy: nltk is not imported at module import)."""
    import sys

    if "nltk" in sys.modules:
        _apply_nltk_path(sys.modules["nltk"])
        return
    # Hook: when nltk is imported later, nltk.data reads NLTK_DATA itself (it is in the env),
    # so nothing else to do. Explicit call available via ensure_nltk_path().


def _apply_nltk_path(nltk_module) -> None:
    p = os.environ["NLTK_DATA"]
    if p not in nltk_module.data.path:
        nltk_module.data.path.insert(0, p)


def ensure_nltk_path() -> str:
    """Import nltk lazily and make sure NLTK_DATA is first in nltk.data.path. Returns the path."""
    import nltk  # noqa: WPS433 (lazy on purpose)

    _apply_nltk_path(nltk)
    return os.environ["NLTK_DATA"]


_prepend_nltk_path()


def now_iso() -> str:
    """UTC ISO 8601 with Z suffix, second precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def env_int(name: str, default: int) -> int:
    """Integer env var with default; empty/invalid falls back to default."""
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def read_json(path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


_schema_cache: dict[str, Any] = {}


def _validator(schema: str):
    # Docs: https://python-jsonschema.readthedocs.io/en/stable/validate/
    from jsonschema import Draft202012Validator, FormatChecker

    if schema not in _schema_cache:
        sch = read_json(SCHEMAS_DIR / f"{schema}.schema.json")
        Draft202012Validator.check_schema(sch)
        _schema_cache[schema] = Draft202012Validator(sch, format_checker=FormatChecker())
    return _schema_cache[schema]


def validate(obj: Any, schema: str) -> None:
    """Raise jsonschema.ValidationError if obj does not match schemas/<schema>.schema.json."""
    from jsonschema import ValidationError

    errors = sorted(_validator(schema).iter_errors(obj), key=lambda e: list(e.absolute_path))
    if errors:
        e = errors[0]
        loc = "/".join(str(p) for p in e.absolute_path) or "<root>"
        raise ValidationError(f"[{schema}] {loc}: {e.message}", validator=e.validator,
                              path=e.absolute_path, instance=e.instance, schema=e.schema)


def write_json(path, obj: Any, schema: str | None = None) -> None:
    """Validate (if schema given), mkdir -p, write compact UTF-8 JSON (ensure_ascii=False)."""
    if schema:
        validate(obj, schema)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def git_commit() -> str | None:
    """$COMMIT_REF (set by Netlify) or `git rev-parse HEAD`; None if unavailable."""
    ref = os.environ.get("COMMIT_REF", "").strip()
    if ref:
        return ref
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, check=True, timeout=10)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


class Timer:
    """with Timer("build_nlp"): ...  -> prints "[build_nlp] done in 12.3s"."""

    def __init__(self, name: str):
        self.name = name
        self.elapsed = 0.0

    def __enter__(self) -> "Timer":
        self._t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.elapsed = time.perf_counter() - self._t0
        status = "done" if exc_type is None else "FAILED"
        print(f"[{self.name}] {status} in {self.elapsed:.1f}s", flush=True)
        return False
