"""Seeded sample of the 515K Hotel Reviews (Barcelona, Milan, Paris) -> build/sample.json.

Owner: data-engineer. Contract: schemas/sample.schema.json (intermediate file, raw text, git-ignored,
NEVER copied to web/).  Run: ``.venv/bin/python -m scripts.data.sample_reviews [--per-city N] [--seed S] [--force]``

Docs relied on:
- pandas.read_parquet: https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html
- DataFrame.sample:    https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.sample.html
- hf_hub_download:     https://huggingface.co/docs/huggingface_hub/guides/download
- HF_HUB_DISABLE_XET:  https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import unicodedata
from typing import Any

# The Xet transfer backend needs cas-server.xethub.hf.co, which some egress proxies block; the plain
# HTTPS path (huggingface.co + its CDN) always works. Must be set before huggingface_hub is imported.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import pandas as pd  # noqa: E402

from scripts.common import (BUILD_DIR, CITIES, CONTRACT_VERSION, Timer, env_int, now_iso,  # noqa: E402
                            read_json, write_json)

DATASET = "Dricz/515k-Hotel-Reviews-In-Europe"
# `refs/convert/parquet` resolved on 2026-12-03 (HfApi.dataset_info(..., revision="refs/convert/parquet").sha)
PARQUET_REF = "refs/convert/parquet"
PARQUET_SHA = "8c0e34020a146fcf5caec2d5798a350f41003086"
PARQUET_FILE = "default/train/0000.parquet"
# Fallback: original CSV at the main commit.
MAIN_SHA = "cdaea79962c5d667dd5177956ef0353001f6ade3"
CSV_FILE = "Hotel_Reviews.csv"

LICENSE_NOTE = ("Kaggle original (jiashenliu/515k-hotel-reviews-data-in-europe): CC0 per Kaggle page; "
                "Hugging Face mirror Dricz/515k-Hotel-Reviews-In-Europe tagged apache-2.0. Booking.com "
                "reviews; used for class coursework, only aggregates are shipped.")

COLUMNS = ["Hotel_Address", "Hotel_Name", "Review_Date", "Positive_Review", "Negative_Review", "Reviewer_Score"]
CITY_CODE = {"Barcelona": "BCN", "Milan": "MIL", "Paris": "PAR"}
NEG_BELOW = 6.0
POS_AT_OR_ABOVE = 8.5
OUT_PATH = BUILD_DIR / "sample.json"
STATS_PATH = BUILD_DIR / "sample_stats.json"

# Bump when clean_text/prepare change in a way that alters sampled text; is_current compares it.
# (Stored in build/sample_stats.json: schemas/sample.schema.json forbids extra keys in params/source.)
CLEANING_VERSION = 2   # 2 = contraction restoration + extended placeholders

# Whole-field placeholders (compared lower-case, without surrounding punctuation/space). Review R1 #3.
PLACEHOLDERS = {
    "no negative", "no positive", "nothing", "n a", "na", "n/a", "none", "nil", "nope",
    "no complaints", "no complaint", "no comment", "no comments", "nothing really", "nothing at all",
    "absolutely nothing", "nothing to dislike", "nothing to complain about", "nothing in particular",
    "none really", "not applicable",
}
_WS = re.compile(r"\s+")

# The source corpus has NO punctuation: apostrophes were replaced by a space ("wasn t", "it s", "i m").
# Restoring them lets VADER see negation ("wasn't clean") and NLTK tokenize "n't" properly (R1 #2, R2 #2).
# Only whitelisted stems are touched, so "hotel s" / "p m" / "the d" stay as they are.
_NT_STEMS = "do|does|did|is|are|was|were|has|have|had|could|would|should|ca|wo|ai|need|must|might|sha"
_NT = re.compile(rf"\b({_NT_STEMS})(n) (t)\b", re.IGNORECASE)          # didn t -> didn't, wo n t (won t) -> won't
_CANT = re.compile(r"\b(can) t\b", re.IGNORECASE)                  # can t -> can't
_PRON = r"i|you|we|they|he|she|it|that|there|who|what|here|where|how|let"
_CONTR = [
    (re.compile(rf"\b(i|you|we|they) (re|ve|ll|d)\b", re.IGNORECASE), lambda m: f"{m[1]}'{m[2]}"),
    (re.compile(r"\b(i) (m)\b", re.IGNORECASE), lambda m: f"{m[1]}'{m[2]}"),
    (re.compile(r"\b(he|she|it|that|there|who|what|here|where|how|let) (s|ll|d)\b", re.IGNORECASE),
     lambda m: f"{m[1]}'{m[2]}"),
    (re.compile(r"\b(would|could|should|might|must) (ve)\b", re.IGNORECASE), lambda m: f"{m[1]}'{m[2]}"),
]


def restore_contractions(text: str) -> str:
    """'wasn t clean' -> "wasn't clean"; 'i m', 'we ve', 'it s', 'can t', 'won t' likewise (ASCII apostrophe)."""
    text = _NT.sub(lambda m: f"{m[1]}{m[2]}'{m[3]}", text)
    text = _CANT.sub(lambda m: f"{m[1]}'t", text)
    for rx, fn in _CONTR:
        text = rx.sub(fn, text)
    return text


# ---------------------------------------------------------------- pure functions (unit-tested)
def extract_city(address: str) -> str | None:
    """City = token before the country at the end of Hotel_Address.

    '... 08019 Barcelona Spain' -> 'Barcelona'; '... London United Kingdom' -> 'London' (two-word country).
    """
    toks = str(address).split()
    if len(toks) < 3:
        return None
    if toks[-2:] == ["United", "Kingdom"]:
        return toks[-3]
    return toks[-2]


def clean_text(value: Any) -> str:
    """Strip, NFC, collapse whitespace, restore contractions; whole-field placeholders -> ''."""
    if value is None or (isinstance(value, float) and value != value):
        return ""
    s = unicodedata.normalize("NFC", str(value))
    s = _WS.sub(" ", s).strip()
    if s.strip(" .!-_").lower() in PLACEHOLDERS:
        return ""
    return restore_contractions(s)


def score_label(score: float, neg_below: float = NEG_BELOW, pos_at_or_above: float = POS_AT_OR_ABOVE) -> str:
    if score < neg_below:
        return "neg"
    if score >= pos_at_or_above:
        return "pos"
    return "neu"


def prepare(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Add city, clean texts/date, keep target cities, drop empty and duplicate rows. Returns (df, stats)."""
    df = df.copy()
    addr_city = {a: extract_city(a) for a in df["Hotel_Address"].dropna().unique()}
    df["city"] = df["Hotel_Address"].map(addr_city)
    stats: dict[str, Any] = {"rows_total": int(len(df))}
    df = df[df["city"].isin(CITIES)].copy()
    stats["rows_target_cities"] = df["city"].value_counts().reindex(CITIES, fill_value=0).astype(int).to_dict()

    df["positive_text"] = df["Positive_Review"].map(clean_text)
    df["negative_text"] = df["Negative_Review"].map(clean_text)
    df["hotel_name"] = df["Hotel_Name"].map(lambda v: _WS.sub(" ", unicodedata.normalize("NFC", str(v))).strip())
    df["review_date"] = pd.to_datetime(df["Review_Date"], format="%m/%d/%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    df["reviewer_score"] = pd.to_numeric(df["Reviewer_Score"], errors="coerce")

    stats["share_empty_positive"] = round(float((df["positive_text"] == "").mean()), 3)
    stats["share_empty_negative"] = round(float((df["negative_text"] == "").mean()), 3)

    both_empty = (df["positive_text"] == "") & (df["negative_text"] == "")
    bad = df["review_date"].isna() | df["reviewer_score"].isna() | (df["hotel_name"] == "")
    stats["dropped_both_empty"] = int(both_empty.sum())
    stats["dropped_bad_fields"] = int((bad & ~both_empty).sum())
    df = df[~both_empty & ~bad]
    n = len(df)
    df = df.drop_duplicates(subset=["city", "hotel_name", "review_date", "reviewer_score",
                                    "positive_text", "negative_text"])
    stats["dropped_duplicates"] = int(n - len(df))
    stats["rows_after_cleaning"] = df["city"].value_counts().reindex(CITIES, fill_value=0).astype(int).to_dict()
    # Deterministic order independent of the source file order.
    df = df.sort_values(["city", "hotel_name", "review_date", "reviewer_score", "positive_text", "negative_text"],
                        kind="mergesort").reset_index(drop=True)
    return df, stats


def sample_city_frames(df: pd.DataFrame, per_city: int, seed: int) -> list[pd.DataFrame]:
    """Same seed + same cleaned frame => same rows. Re-sorted so ids follow the deterministic order."""
    out = []
    for city in CITIES:
        sub = df[df["city"] == city]
        n = min(per_city, len(sub))
        out.append(sub.sample(n=n, random_state=seed).sort_index())
    return out


def to_reviews(frames: list[pd.DataFrame], bands: tuple[float, float] = (NEG_BELOW, POS_AT_OR_ABOVE)) -> list[dict]:
    reviews = []
    for frame in frames:
        for i, row in enumerate(frame.itertuples(index=False), start=1):
            score = round(float(row.reviewer_score), 1)
            reviews.append({
                "id": f"{CITY_CODE[row.city]}-{i:05d}",
                "city": row.city,
                "hotel_name": row.hotel_name,
                "reviewer_score": score,
                "score_label": score_label(score, *bands),
                "positive_text": row.positive_text,
                "negative_text": row.negative_text,
                "review_date": row.review_date,
            })
    return reviews


def build_sample_obj(df: pd.DataFrame, per_city: int, seed: int, source: dict) -> dict:
    reviews = to_reviews(sample_city_frames(df, per_city, seed))
    counts = {c: sum(1 for r in reviews if r["city"] == c) for c in CITIES}
    return {
        "version": CONTRACT_VERSION,
        "generated_at": now_iso(),
        "source": source,
        "params": {"seed": seed, "per_city": per_city,
                   "score_bands": {"neg_below": NEG_BELOW, "pos_at_or_above": POS_AT_OR_ABOVE}},
        "cities": list(CITIES),
        "counts": counts,
        "reviews": reviews,
    }


# ---------------------------------------------------------------- I/O
def load_raw() -> tuple[pd.DataFrame, dict]:
    """Download (cached in HF_HOME) and read the needed columns. Parquet first, CSV fallback."""
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import HfHubHTTPError  # https://huggingface.co/docs/huggingface_hub/package_reference/utilities

    try:
        path = hf_hub_download(repo_id=DATASET, repo_type="dataset", revision=PARQUET_SHA, filename=PARQUET_FILE)
        df = pd.read_parquet(path, engine="pyarrow", columns=COLUMNS)
        source = {"dataset": DATASET, "revision": f"{PARQUET_REF}@{PARQUET_SHA}", "file": PARQUET_FILE,
                  "license_note": LICENSE_NOTE}
    except (OSError, ValueError, ImportError, HfHubHTTPError) as exc:  # network/format problem -> original CSV
        print(f"[sample_reviews] parquet failed ({type(exc).__name__}: {exc}); falling back to CSV", file=sys.stderr)
        path = hf_hub_download(repo_id=DATASET, repo_type="dataset", revision=MAIN_SHA, filename=CSV_FILE)
        df = pd.read_csv(path, usecols=COLUMNS)
        source = {"dataset": DATASET, "revision": MAIN_SHA, "file": CSV_FILE, "license_note": LICENSE_NOTE}
    return df, source


def expected_revision() -> str:
    return f"{PARQUET_REF}@{PARQUET_SHA}"


def is_current(per_city: int, seed: int) -> bool:
    if not OUT_PATH.exists():
        return False
    try:
        if read_json(STATS_PATH).get("cleaning_version") != CLEANING_VERSION:
            return False
        cur = read_json(OUT_PATH)
        return (cur["params"]["seed"] == seed and cur["params"]["per_city"] == per_city
                and cur["params"]["score_bands"] == {"neg_below": NEG_BELOW, "pos_at_or_above": POS_AT_OR_ABOVE}
                and cur["source"]["revision"] == expected_revision() and cur["source"]["file"] == PARQUET_FILE)
    except (KeyError, ValueError, OSError):
        return False


def run(per_city: int, seed: int, force: bool = False) -> None:
    with Timer("sample_reviews"):
        if not force and is_current(per_city, seed):
            print(f"[sample_reviews] {OUT_PATH} is current (seed={seed}, per_city={per_city}); skipping")
            return
        raw, source = load_raw()
        df, stats = prepare(raw)
        obj = build_sample_obj(df, per_city, seed, source)
        dist = {c: {lab: sum(1 for r in obj["reviews"] if r["city"] == c and r["score_label"] == lab)
                    for lab in ("neg", "neu", "pos")} for c in CITIES}
        stats["score_label_distribution_sample"] = dist
        stats["params"] = obj["params"]
        stats["cleaning_version"] = CLEANING_VERSION
        write_json(OUT_PATH, obj, schema="sample")
        write_json(STATS_PATH, stats)
        print(f"[sample_reviews] wrote {OUT_PATH} counts={obj['counts']}")
        print(f"[sample_reviews] stats={stats}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--per-city", type=int, default=env_int("SAMPLE_PER_CITY", 3000))
    ap.add_argument("--seed", type=int, default=env_int("SEED", 2026))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.per_city, a.seed, a.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
