# pandas.read_parquet and cleaning recipe

**Sources (official docs, retrieved Dec 2026):**
- https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html
- https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.sample.html

```python
import pandas as pd
df = pd.read_parquet(path, engine="pyarrow", columns=["Hotel_Address","Positive_Review","Negative_Review","Reviewer_Score"],
                     filters=[("Reviewer_Score", ">=", 0)])
```
- `engine="auto"` tries pyarrow then fastparquet. `columns=` reads only those columns (saves memory). `filters=` pushes row filters down to pyarrow (list of tuples = AND; list of lists = OR).
- For CSV mirrors use `pd.read_csv(path, usecols=[...])`.

## Recipe
```python
df["city"] = df["Hotel_Address"].str.split().str[-2]          # 'Barcelona Spain' -> 'Barcelona'
df = df[df.city.isin(["Barcelona","Milan","Paris"])]
for col, pol in [("Positive_Review","pos"), ("Negative_Review","neg")]:
    s = df[col].str.strip(); s = s[~s.str.fullmatch(r"No (Positive|Negative)", case=False)]
sample = df.groupby("city", group_keys=False).sample(n=3000, random_state=SEED)
```
- Drop duplicates and empty strings. Record row counts at each step in a build log.
