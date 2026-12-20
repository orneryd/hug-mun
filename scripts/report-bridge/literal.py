"""Counterfactual reader ignoring every exact-copy marker when matching events."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment_citations import measure
from measure import save
from reader import load
from role_match_score import records
from timeline_axes import keywords

from repeat import MODES, encode


def run(s, notes, out, *, study="report-bridge/repeat", methods=MODES):
    verify(notes, out, "seal.csv", study)
    original = {
        (r["name"], r["method"]): int(r["strict"])
        for r in csv_rows(out / "ordering.csv")
    }
    last = None
    results = []
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            last = scope
            pages = load(out / "pack" / (scope + ".json"))
        for m in methods:
            page = pages[name][m]
            rows = page["rows"]
            skip = (
                set(encode(bank, rows, set(page["new"]))[1])
                if page["mode"] == "repeat"
                else set()
            )
            lookup = defaultdict(list)
            for i, (k, j, a, b) in enumerate(rows, 1):
                if i not in skip:
                    lookup[k].append(keywords(bank[k][j][2][a:b]))
            count = measure(groups, ref, lookup, True)[1]
            full = original[name, m]
            before = original[name, "source"]
            assert count <= full and before <= full
            results.append(
                {
                    "name": name,
                    "method": m,
                    "reference_lines": len(skip),
                    "before": before,
                    "decoded": full,
                    "literal": count,
                }
            )
    assert len(results) == 200 * len(methods)
    save(
        out / "literal.csv",
        [
            {
                "method": m,
                "decoded": sum(x["decoded"] for x in results if x["method"] == m),
                "literal": sum(x["literal"] for x in results if x["method"] == m),
                "lost": sum(
                    x["literal"] < x["decoded"] for x in results if x["method"] == m
                ),
                "improved": sum(
                    x["literal"] > x["before"] for x in results if x["method"] == m
                ),
                "regressed": sum(
                    x["literal"] < x["before"] for x in results if x["method"] == m
                ),
            }
            for m in methods
        ],
    )
    save(
        out / "changes-only.csv",
        [
            x
            for x in results
            if x["before"] != x["decoded"] or x["literal"] != x["decoded"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
