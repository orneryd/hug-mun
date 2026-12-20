"""Check both rubric views and paired ordering changes only after sealing."""

import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from score_space import grade

from choose import METHODS


def run(s, notes, base, out):
    verify(notes, out, "vehicle-seal.csv", "action-index")
    grade(
        s,
        notes,
        base,
        out,
        "action-index",
        ("linked", "source", *METHODS),
        {"linked": "linked", "source": "Pair"},
        "source-space/extra",
        ("offered", "used", "displaced", "freed", "further", "suffix", "related"),
    )
    comparisons = []
    order = csv_rows(out / "ordering.csv")
    for control in ("one", "plain", "explicit", "append", "source"):

        def scores(m):
            return {
                r["name"]: int(r["strict"]) / int(r["targets"])
                for r in order
                if r["method"] == m
            }

        a, b = scores(control), scores("Pair")
        assert len(a) == len(b) == 200 and a.keys() == b.keys()
        comparisons.append(
            {
                "control": control,
                "mean_before": sum(a.values()) / len(a),
                "mean_after": sum(b.values()) / len(b),
                **paired({k: (x, b[k]) for k, x in a.items()}),
            }
        )
    save(out / "paired-order.csv", comparisons)

    key = {
        r["id"]: int(r["index"])
        for r in csv_rows(notes / "missing-fields/fragments.csv")
    }
    summaries = []
    for stage in ("arrival", "final"):
        for method in METHODS:
            rows = [
                r
                for r in csv_rows(out / "vehicles.csv")
                if r["stage"] == stage and r["method"] == method
            ]
            assert len(rows) == 18 and {r["report"] for r in rows} == set(key)
            expected = [key[r["report"]] for r in rows]
            hits = [list(map(int, r["destinations"].split())) for r in rows]
            found = sum(x > 0 and x in y for x, y in zip(expected, hits))
            summaries.append(
                {
                    "stage": stage,
                    "method": method,
                    "searches": len(rows),
                    "guided": sum(int(r["guided"]) for r in rows),
                    "hidden": sum(x > 0 for x in expected),
                    "found": found,
                    "first_match": sum(
                        int(x > 0 and bool(y) and x == y[0])
                        for x, y in zip(expected, hits)
                    ),
                    "extra_spans": sum(len(y) for y in hits) - found,
                    "no_target_with_extra": sum(
                        x <= 0 and bool(y) for x, y in zip(expected, hits)
                    ),
                    "max_chars": max(int(r["chars"]) for r in rows),
                }
            )
    save(out / "fragments.csv", summaries)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
