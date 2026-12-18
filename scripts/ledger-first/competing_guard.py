"""Post hoc ambiguity diagnostic on the reserved excerpts. No guesses about missing years."""

import re
import sys
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from clock_dates import MONTHS, D, M, civil
from competing import extract
from endpoint_refs import features, fragments
from joint_refs import hide, rank
from measure import save
from neighbor_trial import proof
from reader import load

BOUND = re.compile(
    rf"\b(?:by|due(?:\s+on)?|deadline(?:\s+is)?)\s+(\d{{4}}-\d{{2}}-\d{{2}}|({M})\s+({D})(?:,?\s+(\d{{4}}))?)(?![\w-])",
    re.IGNORECASE,
)
COUNT = re.compile(
    r"(?<![\w./-])(\d{1,5})\s+([a-z]{3,}(?:\s+(?!(?:for|with|from|before|after|and|the|under|during|until)\b)[a-z]{3,}){0,2})\b",
    re.IGNORECASE,
)
UNSAFE = re.compile(
    r"\b(?:not|never|no longer|instead|updated|actually|correction|cancelled|canceled)\b",
    re.IGNORECASE,
)


def deadline(text):
    matches = list(BOUND.finditer(text))
    if len(matches) != 1 or UNSAFE.search(text):
        return None
    m = matches[0]
    try:
        if m[2]:
            month = MONTHS[m[2].rstrip(".").lower()]
            day = int(re.match(r"\d+", m[3])[0])
            year = int(m[4]) if m[4] else None
            # Validate the month/day. The leap-year sentinel is never returned.
            date(year if year is not None else 2000, month, day)
            return year, month, day
        d = date.fromordinal(civil(m[1]))
        return d.year, d.month, d.day
    except (KeyError, ValueError):
        return None


def plan(item, when, count, unit):
    return {
        "turn": item["turn"],
        "year": when[0] or 0,
        "month": when[1],
        "day": when[2],
        "count": count,
        "units": unit,
    }


def competing_counts(ref, items, trace=None):
    wanted = features(hide(ref))
    if re.search(
        r"\d|\b(?:first|last|latest|earliest|original|previous|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        ref,
        re.IGNORECASE,
    ):
        return None
    found = []
    for item in items:
        text = item["quote"]
        when = deadline(text)
        if not when:
            continue
        counts = [
            (int(m[1]), m[2].lower().removesuffix("s"))
            for m in COUNT.finditer(BOUND.sub("", text))
            if all(word.removesuffix("s") in wanted for word in m[2].lower().split())
        ]
        if len(counts) != 1 or not counts[0][0]:
            continue
        for scored in rank(hide(ref), [item]):
            found.append((scored, when, counts[0]))
    found.sort(key=lambda x: (-x[0]["score"], x[0]["turn"], x[0]["lo"]))
    for (a, d1, (n1, u1)), (b, d2, (n2, u2)) in combinations(found, 2):
        shared = len(features(a["text"]) & features(b["text"]) & wanted)
        distinct = d1[1:] != d2[1:] or (None not in (d1[0], d2[0]) and d1[0] != d2[0])
        reject = (
            a["turn"] != b["turn"]
            and u1 == u2
            and n1 != n2
            and distinct
            and shared >= 2
        )
        if trace is not None:
            trace.append(
                (
                    {
                        "a": plan(a, d1, n1, u1),
                        "b": plan(b, d2, n2, u2),
                        "shared": shared,
                    },
                    reject,
                )
            )
        if reject:
            return [a["turn"], b["turn"]]
    return None


def diagnostic(root, lab, prior, notes):
    old = {r["name"]: r for r in csv_rows(prior / "ordered.csv") if r["arm"] == "self"}
    results = []
    requests = []
    expected = []
    for name, p in load(lab / "reserve/packets.json").items():
        scope = name.rsplit("-", 1)[0]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        items = [
            x
            for x in extract(raw, p["ids"])
            if x["quote"] in excerpt(p["evidence"], x["turn"])
        ]
        blocked = []
        trace = []
        for side, ref in zip("AB", fragments(p["question"]) or []):
            pair = competing_counts(ref, items, trace)
            if pair:
                blocked.append(side + " " + " ".join(map(str, pair)))
        r = old[name]
        gap = int(r["gap"]) if r["gap"] else None
        requests.append({"rows": [pair for pair, _ in trace], "gap": gap})
        expected.append([[v for _, v in trace], None if blocked else gap])
        results.append(
            {
                "name": name,
                "ask": int(bool(blocked)),
                "alternatives": " / ".join(blocked),
                "previous_gap": r["gap"],
                "previous_match": r["match"],
                "previous_mismatch": r["mismatch"],
            }
        )
    assert len(results) == 200
    assert proof("Competing", requests) == expected
    print("typed comparisons", sum(len(row["rows"]) for row in requests))
    (notes / "competing-axioms.txt").write_bytes(
        (lab / "build/competing-axioms.txt").read_bytes()
    )
    save(notes / "ambiguity.csv", results)
    print(
        Counter(
            (x["ask"], x["previous_match"], x["previous_mismatch"]) for x in results
        )
    )
    print([x for x in results if x["ask"]][:12])


if __name__ == "__main__":
    diagnostic(*map(Path, sys.argv[1:]))
