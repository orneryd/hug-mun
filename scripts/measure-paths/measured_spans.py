"""Literal measurements with offsets, local activity cues and no promotion."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from binding_ingest import COUNT, NOTCOUNT, UNITS
from discover import save, sha
from packet import bank_for, checks
from timeline_axes import keywords

MONTHS = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]
MONTH = {a: str(i) for i, m in enumerate(MONTHS, 1) for a in (m, m[:3])}
N = r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
MONTH_RE = "|".join(sorted(MONTH, key=len, reverse=True))
UNITS_RE = "|".join(map(re.escape, sorted(UNITS, key=lambda x: (-len(x), x))))
EXTRA = "week|month|year|mile|hour|minute|second|point"
PATTERN = re.compile(
    rf"(?<!\w)(?:(?P<month>{MONTH_RE})\.?\s+(?P<day>3[01]|[12]\d|0?[1-9])(?:st|nd|rd|th)?(?:,?\s+(?P<year>(?:19|20)\d\d))?"
    rf"|(?P<clock>(?:2[0-3]|[01]?\d):[0-5]\d(?:\s*[ap]m)?)"
    rf"|(?P<currency>[$£€])\s*(?P<price>{N})"
    rf"|(?P<n>{N})\s*(?P<unit>{UNITS_RE}|(?:{EXTRA})s?)"
    rf"|(?P<code>[a-z]+\d[a-z0-9-]*|\d+[a-z][a-z0-9-]*)"
    rf"|(?P<count>{N}))(?<!-)(?!\w)",
    re.IGNORECASE,
)
SYMBOL = re.compile(
    r"\b(?:first|last|second|third|final|starts?|ends?)\s+(?:(?:one|two|three|four|characters?|symbols?|digits?|looked|like|in|with|are|is|was|were)\s+){1,5}([A-Z0-9]{1,6})\b",
    re.IGNORECASE,
)
BOUNDARY = re.compile(
    r"[;!?|\n]|\.(?:\s|$)|\b(?:but|whereas|while|and)\b", re.IGNORECASE
)
FAST = re.compile(r"\d|(?:symbol|character)", re.IGNORECASE)
COMMON = {
    "year",
    "day",
    "week",
    "hour",
    "month",
    "time",
    "minute",
    "second",
    "percent",
    "first",
    "last",
    "number",
    "much",
    "many",
    "total",
    "date",
    "weekend",
    "price",
    "cost",
}


def topics(s):
    return {
        x for x in keywords(s) if x.isalpha() and x not in COMMON and x not in MONTH
    }


def local(text, start, end):
    left = text[max(0, start - 85) : start]
    right = text[end : end + 85]
    return sorted(topics(BOUNDARY.split(left)[-1] + " " + BOUNDARY.split(right)[0]))


def tokenize(text):
    # [start, end, unit, literal value, local terms]. Offsets index Unicode code points.
    if not FAST.search(text):
        return []
    spans = []

    def add(start, end, kind, value):
        spans.append([start, end, kind, value, local(text, start, end)])

    for m in PATTERN.finditer(text):
        start, end = m.span()
        if m["month"]:
            day = int(m["day"])
            month = MONTH[m["month"].lower()]
            if day > (
                29 if month == "2" else 30 if month in ("4", "6", "9", "11") else 31
            ):
                continue
            value = f"{m['year'] or '?'}-{month}-{day}"
            kind = "calendar"
        elif m["clock"]:
            value = re.sub(r"\s", "", m[0].lower())
            kind = "clock"
        elif m["code"]:
            if re.fullmatch(r"\d+(?:st|nd|rd|th)", m[0], re.IGNORECASE):
                continue
            kind = "identifier"
            value = m[0].upper()
        elif m["count"]:
            noun = COUNT.match(text[end:])
            if (
                not noun
                or noun[1].lower() in NOTCOUNT
                or text[max(0, start - 1) : start] in (".", "/", "#")
                or text[end : end + 1] == "/"
            ):
                continue
            kind = "count-" + noun[1].lower()
            end += noun.end()
            value = m[0].replace(",", "")
        else:
            token = (m["unit"] or m["currency"]).lower()
            if token in UNITS:
                dimension, factor = UNITS[token]
                kind = f"{dimension}@{factor}"
            else:
                kind = token.rstrip("s")
            value = (m["n"] or m["price"]).replace(",", "")
        add(start, end, kind, value)
    for m in SYMBOL.finditer(text):
        start, end = m.span(1)
        if (m[1].isdigit() or m[1].isupper()) and not any(
            a < end and b > start for a, b, *_ in spans
        ):
            add(start, end, "identifier", m[1].upper())
    return sorted(spans)


def build(s, notes, out):
    graphs, _ = checks(notes)
    folder = out / "observations"
    folder.mkdir()
    counts = Counter()
    files = []
    for scope in sorted(graphs):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        data = {}
        for k, rows in bank.items():
            data[k] = [tokenize(r[2]) for r in rows]
            counts["reports"] += 1
            counts["assertions"] += len(rows)
            for r, items in zip(rows, data[k], strict=True):
                counts["with_values"] += bool(items)
                for a, b, unit, value, terms in items:
                    assert r[2][a:b] and unit and value
                    counts["annotated"] += 1
                    counts["activity"] += bool(terms)
                    counts["qualified"] += bool(r[4])
        path = folder / (scope + ".json")
        path.write_text(json.dumps(data, separators=(",", ":")))
        files.append({"file": str(path.relative_to(out)), "sha256": sha(path)})
        print(scope, flush=True)
    assert len(files) == 101
    save(out / "ingestion.csv", [dict(counts)])
    save(out / "inventory.csv", files)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
