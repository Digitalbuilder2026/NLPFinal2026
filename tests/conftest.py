"""Shared fixtures. Docs: https://docs.pytest.org/en/stable/how-to/fixtures.html
jsonschema: https://python-jsonschema.readthedocs.io/en/stable/validate/
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

_RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$")


def make_format_checker() -> FormatChecker:
    """jsonschema only enforces "date-time" if rfc3339-validator is installed (it is not in .venv),
    so register an equivalent strict check; otherwise format errors pass silently."""
    fc = FormatChecker()

    @fc.checks("date-time", raises=ValueError)
    def _dt(value):
        if not isinstance(value, str):
            return True
        if not _RFC3339.match(value):
            raise ValueError(value)
        datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
        return True

    return fc


ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("NLTK_DATA", str(ROOT / ".cache" / "nltk_data"))


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def schemas():
    """Callable: schemas('eval') -> parsed schemas/eval.schema.json."""
    def load(name: str) -> dict:
        return json.loads((ROOT / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
    return load


@pytest.fixture(scope="session")
def validator(schemas):
    """Callable: validator('eval') -> Draft 2020-12 validator with format checking."""
    def make(name: str) -> Draft202012Validator:
        return Draft202012Validator(schemas(name), format_checker=make_format_checker())
    return make
