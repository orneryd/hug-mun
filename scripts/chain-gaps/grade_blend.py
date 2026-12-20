"""Measure the exploratory space allocation after layouts have been frozen."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save
from repeat import unpack
from score_bridge import coverage
from score_space import grade

from blend import ARMS
from grade_gaps import diagnose


def compare(out, aligned, methods, fields):
    data = csv_rows(out / "paths.csv")
    rows = []
    for subset in ("all", "ordering"):
        part = [r for r in data if subset == "all" or (r["name"], "prior") in aligned]
        assert len(part) == (2000 if subset == "all" else 200)
        for m in methods:
            metrics = {k: sum(int(r[m + "_" + k]) for r in part) for k in fields}
            if m.startswith("keep"):
                assert not metrics["removed"]
            rows.append(
                {
                    "scope": subset,
                    "method": m,
                    "n": len(part),
                    "max_chars": max(int(r[m + "_chars"]) for r in part),
                    **metrics,
                }
            )
    save(out / "allocation.csv", rows)


def run(s, notes, budget, out):
    controls = {m: m for m in ("linked", "source", "prior", "direct")}
    grade(
        s,
        notes,
        budget,
        out,
        "chain-gaps/blend",
        (*controls, *ARMS),
        controls,
        "chain-gaps",
        ("spans", "reports", "removed"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("prior", "direct", *ARMS))
    diagnose(s, out, ARMS)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
