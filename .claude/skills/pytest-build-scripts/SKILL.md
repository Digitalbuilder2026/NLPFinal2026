---
name: pytest-build-scripts
description: "pytest tests for the Python build scripts and JSON contracts (schemas, small fixtures, tmp_path, approx). Use when writing or running Python tests."
metadata:
  roster-code: F5
  owners: [qa-engineer]
  shared-with: [nltk-expert, spacy-expert, data-engineer, mt-engineer]
---

# pytest for build scripts (F5)

**Owner (accountable):** `qa-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `data-engineer`, `mt-engineer`

- Tests in `tests/test_*.py`; run `pytest -q`.
- Use tiny fixture corpora (10–20 reviews) so tests run in seconds without downloads.
- Validate every build output against `schemas/*.json` (jsonschema).
- Use `tmp_path` for output dirs and `pytest.approx` for floats.
- Mark network-dependent tests `@pytest.mark.network` and skip by default.
- Reference: `knowledge/qa-engineer/01-pytest.md` · https://docs.pytest.org/en/stable/getting-started.html
