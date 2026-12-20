"""Constrain route options with position-bound tokens from the same fictional report."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import load
from specialist_extract import fictional

POSITIONS = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4, "last": -1}
SLOT = re.compile(
    r"\b(first|second|third|fourth|fifth|last)\s+(?:symbol|character|digit|letter)\s+(?:is\s+|was\s+)?([a-z0-9])\b",
    re.IGNORECASE,
)
EDGE = re.compile(
    r"\b(first|last)\s+(two|three|four)(?:\s+(?:symbols|characters|digits|letters))?\s+(?:looked like\s+|were\s+)?([a-z0-9]+)\b",
    re.IGNORECASE,
)
FIELD = re.compile(
    r"\b(?:plate|tag|identifier|serial)(?:\s+number)?\s+(starts? with|ends? in|beginning|started|reads?|is)\s+([a-z0-9]+)\b",
    re.IGNORECASE,
)
UNCERTAIN = re.compile(
    r"\b(?:looked like|maybe|possibly|glare|unsure|might|uncertain|probably|blurred|not|correction|instead|said|heard|relay\w*|repeat\w*|two (?:cars|vehicles))\b",
    re.IGNORECASE,
)


def tokens(text, width):
    for match in SLOT.finditer(text):
        idx = POSITIONS[match[1].lower()]
        if idx < width:
            yield idx % width, match[2].upper()
    for match in EDGE.finditer(text):
        n = {"two": 2, "three": 3, "four": 4}[match[2].lower()]
        if len(match[3]) == n <= width:
            yield (0 if match[1].lower() == "first" else width - n), match[3].upper()
    for match in FIELD.finditer(text):
        value = match[2].upper()
        how = match[1].lower()
        if (
            not 1 <= len(value) <= width
            or how in ("read", "reads", "is")
            and len(value) != width
        ):
            continue
        yield (width - len(value) if how.startswith("end") else 0), value


def extract(spans, width):
    seen = {}
    soft = False
    conflict = False
    for j, x in enumerate(spans):
        for start, value in tokens(x[2], width):
            # A neighboring qualifier can invalidate a reading, never establish a new one.
            soft |= bool(
                x[4]
                or any(UNCERTAIN.search(y[2]) for y in spans[max(0, j - 1) : j + 2])
            )
            for i, c in enumerate(value, start):
                if i in seen and seen[i] != c:
                    conflict = True
                seen[i] = c
    return seen, soft, conflict


def narrow(options, registry, fields, soft, conflict):
    if not options:
        return [], "unknown"
    if conflict:
        return [], "conflict"
    result = options
    if not soft and len(fields) >= 2:
        result = [
            i for i in options if all(registry[i][j] == c for j, c in fields.items())
        ]
    return result, (
        "accepted" if len(result) == 1 else "ambiguous" if result else "conflict"
    )


def predict(notes, lab):
    reports, spec = fictional(notes / "temporal-agreement")
    routes = {
        (r["report"], r["cut"]): r
        for r in csv_rows(notes / "temporal-origin-intersection/early/distinct.csv")
        if r["view"] == "original"
    }
    source = lab / "graph/fiction.json"
    assert sha(source) == next(
        r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
        if r["scope"] == "fiction"
    )
    bank = load(source)[1]
    rows = []
    checks = []
    for i, report in enumerate(reports, 1):
        spans = bank[str(i)]
        assert all(report["text"][a:b] == text for a, b, text, *_ in spans)
        for cut in ("arrival", "final"):
            route = routes[report["id"], cut]
            registry = {}
            for v, tag, _, _, received in spec["anchors"]:
                if cut == "arrival" and received > int(report["received"]):
                    continue
                k = int(v[1:])
                assert registry.setdefault(k, tag) == tag
            widths = {len(t) for t in registry.values()}
            assert len(widths) == 1
            fields, soft, conflict = extract(spans, widths.pop())
            options = list(map(int, route["options"].split()))
            assert set(options) <= registry.keys()
            kept, status = narrow(options, registry, fields, soft, conflict)
            answer = kept[0] if len(kept) == 1 else 0
            matches = [
                i
                for i in options
                if all(registry[i][j] == c for j, c in fields.items())
            ]
            checks.append(
                {
                    "pool": options,
                    "hits": matches,
                    "hard": not soft and len(fields) >= 2,
                    "conflict": conflict,
                    "expected": kept,
                }
            )
            rows.append(
                {
                    "report": report["id"],
                    "cut": cut,
                    "before": route["answer"],
                    "fields": len(fields),
                    "qualified": int(soft),
                    "status": status,
                    "after": answer,
                    "pool": " ".join(map(str, kept)),
                }
            )
    assert len(rows) == 40
    save(lab / "fragments.csv", rows)
    (lab / "fragments.json").write_text(json.dumps(checks))


def score(notes, lab):
    assert sha(lab / "fragments.csv") == sha(
        notes / "temporal-event-requery/fragments.csv"
    )
    truth = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = []
    for cut in ("arrival", "final"):
        counts = Counter()
        for row in csv_rows(lab / "fragments.csv"):
            if row["cut"] != cut:
                continue
            key = truth[row["report"]]
            if key["origin"] != row["report"]:
                assert row["after"] == "0"
                counts["relays"] += 1
                continue
            counts["n"] += 1
            counts["withheld"] += row["after"] == "0"
            counts["in_set"] += key["entity"][1:] in row["pool"].split()
            counts[
                "correct"
                if key["entity"] == "v" + row["after"]
                else "wrong"
                if int(row["after"])
                else row["status"]
            ] += 1
        assert counts["relays"] == 2 and counts["n"] == 18
        totals.append(
            {
                "cut": cut,
                **{
                    k: counts[k]
                    for k in (
                        "n",
                        "correct",
                        "wrong",
                        "ambiguous",
                        "unknown",
                        "conflict",
                        "withheld",
                        "in_set",
                        "relays",
                    )
                },
            }
        )
    save(lab / "fragment-scores.csv", totals)


if __name__ == "__main__":
    {"predict": predict, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
