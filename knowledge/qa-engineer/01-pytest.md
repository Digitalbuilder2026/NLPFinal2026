# pytest basics for the build scripts

**Sources (official docs, retrieved Dec 2026):**
- https://docs.pytest.org/en/stable/getting-started.html
- https://docs.pytest.org/en/stable/how-to/tmp_path.html
- https://docs.pytest.org/en/stable/how-to/mark.html
- https://python-jsonschema.readthedocs.io/en/stable/validate/

```python
# tests/test_contracts.py
import json, pytest
from jsonschema import validate
@pytest.mark.parametrize("name", ["gazetteer", "phrasebook", "insights", "eval"])
def test_contract(name):
    validate(json.load(open(f"web/public/data/{name}.json")), json.load(open(f"schemas/{name}.schema.json")))
def test_vader_threshold(tmp_path):
    ...
    assert score == pytest.approx(-0.62, abs=0.05)
```
- pytest discovers `test_*.py` / `*_test.py` files and `test_*` functions. Plain `assert` with rich failure output.
- `pytest.raises(Error)` for expected exceptions; `tmp_path` fixture for temporary dirs; `@pytest.mark.parametrize` for tables.
- Custom marks (`@pytest.mark.network`) must be registered in `pytest.ini`/`pyproject.toml`; skip by default with `-m "not network"`.
- Run `pytest -q`. Fixtures in `tests/fixtures/` (10–20 reviews) so tests need no downloads.
