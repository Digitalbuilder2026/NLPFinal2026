---
name: pandas-parquet-cleaning
description: "Load, sample and clean the 515K Hotel Reviews Parquet with pandas/pyarrow (city extraction, 'No Negative' placeholders, seeded sampling). Use for any corpus preparation step."
metadata:
  roster-code: B1
  owners: [data-engineer]
  shared-with: [nltk-expert, spacy-expert, evaluation-analyst]
---

# pandas/pyarrow loading and cleaning (B1)

**Owner (accountable):** `data-engineer`
**Shared with (working competence):** `nltk-expert`, `spacy-expert`, `evaluation-analyst`

- `pd.read_parquet(path_or_url, columns=[...])` (requires pyarrow; `filters=[(col, op, val)]` for row filtering).
- City = last tokens of `Hotel_Address` ("... Barcelona Spain"); handle "London United Kingdom".
- Drop placeholder texts `"No Negative"` / `"No Positive"`; strip whitespace; dedupe.
- Sample ~3,000 reviews per target city (Barcelona, Milan, Paris) with a fixed `random_state` and record it.
- Ship only aggregates to the site, never raw review text.
- Reference: `knowledge/data-engineer/01-dataset-515k.md`, `04-pandas-read-parquet.md` · https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html
