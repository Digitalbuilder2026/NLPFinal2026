"""Entity masking for MT (owner: mt-engineer; spacy-expert reviews).

Byte-for-byte the same algorithm as web/src/entities.js; both are tested against the shared cases in
scripts/mt/masking_cases.json (tests/test_masking.py and web/scripts/test-entities.mjs).

Algorithm
1. NFC-normalize the text (offsets returned refer to the NFC text).
2. For EVERY gazetteer entry, including mask == false ones (a missing flag counts as true), find all
   occurrences of its NFC, lower-cased text. Lower-casing is per character and keeps the string length, so offsets
   stay valid. An occurrence counts only on Unicode word boundaries: the neighbouring character
   (if any) must not be a letter, number or combining mark (categories L*, N*, M*), checked only on
   edges where the entry itself starts/ends with such a character.
3. Longest match wins: sort candidates by (length desc, start asc, entry order) and accept greedily
   when they do not overlap an already accepted one. Placeholders are numbered left to right.
4. Placeholder format: XENT{n}X, n from 0 (doc 07).
5. unmask(): regex XENT\\s*(\\d+)\\s*X, case-insensitive; each placeholder must occur exactly once,
   otherwise ok=False (the caller falls back to translating the unmasked sentence).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Callable

_PLACEHOLDER_RE = re.compile(r"XENT\s*(\d+)\s*X", re.IGNORECASE)


_FOLD = {"\u2019": "'", "\u02bc": "'", "\u2018": "'", "\u00a0": " ", "\u202f": " "}


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def _lower(s: str) -> str:
    """Length-preserving per-character lower-casing (e.g. 'İ' would change length; keep it as is).

    Also folds (matching copy only; offsets and returned entity text keep the original characters):
    apostrophe look-alikes U+2019, U+02BC, U+2018 -> "'" and NBSP / narrow NBSP U+00A0, U+202F -> " ",
    so "Musée d’Orsay" matches "Musée d'Orsay" and "Gare\u00a0de Lyon" matches "Gare de Lyon".
    """
    out = []
    for c in s:
        if c in _FOLD:
            out.append(_FOLD[c])
            continue
        low = c.lower()
        out.append(low if len(low) == len(c) else c)
    return "".join(out)


def _is_word(c: str) -> bool:
    return unicodedata.category(c)[0] in ("L", "N", "M")


def find_entities(text: str, entries: list[dict]) -> list[dict]:
    """Longest-match, case-insensitive, word-boundary, non-overlapping entity spans over ALL entries.

    Returns [{"text" (as written in the NFC-normalized input), "label", "start", "end", "mask", "canonical"?}]
    sorted by start. start/end are offsets into NFC(text), NOT necessarily into the raw input.
    """
    text = _nfc(text)
    low = _lower(text)
    cands: list[tuple[int, int, int]] = []  # (start, end, entry_index)
    for idx, e in enumerate(entries):
        needle = _lower(_nfc(e["text"]))
        if not needle:
            continue
        check_left = _is_word(needle[0])
        check_right = _is_word(needle[-1])
        pos = low.find(needle)
        while pos != -1:
            end = pos + len(needle)
            ok = True
            if check_left and pos > 0 and _is_word(text[pos - 1]):
                ok = False
            if ok and check_right and end < len(text) and _is_word(text[end]):
                ok = False
            if ok:
                cands.append((pos, end, idx))
            pos = low.find(needle, pos + 1)
    cands.sort(key=lambda c: (-(c[1] - c[0]), c[0], c[2]))
    taken: list[tuple[int, int, int]] = []
    for c in cands:
        if all(c[1] <= t[0] or c[0] >= t[1] for t in taken):
            taken.append(c)
    taken.sort(key=lambda c: c[0])
    out = []
    for start, end, idx in taken:
        e = entries[idx]
        item = {"text": text[start:end], "label": e.get("label"), "start": start, "end": end,
                "mask": e.get("mask", True) is not False}
        if e.get("canonical"):
            item["canonical"] = e["canonical"]
        out.append(item)
    return out


def mask(text: str, entries: list[dict]) -> tuple[str, list[dict]]:
    """Replace entities by XENT{n}X. Returns (masked_text, [{"placeholder","text","label"}])."""
    text = _nfc(text)
    spans = [s for s in find_entities(text, entries) if s["mask"]]
    parts, mapping, last = [], [], 0
    for n, s in enumerate(spans):
        ph = f"XENT{n}X"
        parts.append(text[last:s["start"]])
        parts.append(ph)
        mapping.append({"placeholder": ph, "text": s["text"], "label": s["label"]})
        last = s["end"]
    parts.append(text[last:])
    return "".join(parts), mapping


def unmask_detail(text: str, mapping: list[dict]) -> dict:
    """Restore originals; report {"text","ok","missing":[n],"duplicated":[n],"unknown":[n]}."""
    by_n = {}
    for m in mapping:
        g = _PLACEHOLDER_RE.fullmatch(m["placeholder"])
        if g:
            by_n[int(g.group(1))] = m
    counts: dict[int, int] = {}
    unknown: list[int] = []

    def repl(g: re.Match) -> str:
        n = int(g.group(1))
        if n not in by_n:
            if n not in unknown:
                unknown.append(n)
            return g.group(0)
        counts[n] = counts.get(n, 0) + 1
        return by_n[n]["text"]

    restored = _PLACEHOLDER_RE.sub(repl, text)
    missing = sorted(n for n in by_n if counts.get(n, 0) == 0)
    duplicated = sorted(n for n, c in counts.items() if c > 1)
    return {"text": restored, "ok": not (missing or duplicated or unknown),
            "missing": missing, "duplicated": duplicated, "unknown": unknown}


def unmask(text: str, mapping: list[dict]) -> tuple[str, bool]:
    """Tolerant restore (case/spaces). ok=False if any placeholder is missing, duplicated or unknown."""
    r = unmask_detail(text, mapping)
    return r["text"], r["ok"]


def translate_with_masking(texts: list[str], direction: str, entries: list[dict],
                           translate_fn: Callable[[list[str], str], list[str]]) -> list[dict]:
    """Mask -> translate -> unmask; re-translate unmasked when a placeholder is lost (fallback).

    Returns [{"source","masked","output","fallback","n_entities"}] in input order. Same rule as the
    browser (web/src/translator.js). `translate_fn(list_of_text, direction) -> list_of_text`.
    """
    prepared = [mask(t, entries) for t in texts]
    raw = translate_fn([m for m, _ in prepared], direction)
    results, redo = [], []
    for i, (src, (masked, mapping), hyp) in enumerate(zip(texts, prepared, raw)):
        if mapping:
            restored, ok = unmask(hyp, mapping)
        else:
            restored, ok = hyp, True
        results.append({"source": src, "masked": masked, "output": restored,
                        "fallback": not ok, "n_entities": len(mapping)})
        if not ok:
            redo.append(i)
    if redo:
        plain = translate_fn([texts[i] for i in redo], direction)
        for i, out in zip(redo, plain):
            results[i]["output"] = out
    return results
