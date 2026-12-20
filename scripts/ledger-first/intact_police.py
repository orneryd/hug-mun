"""Smallest supporting report sets conditional on registry anchors at the cutoff."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import conflicts, domains, inputs, worlds
from clauses import csv_rows
from measure import save


def options(pool, bad, target, others):
    subset = {k: pool[k] for k in (target, *others)}
    return {path[target][0] for path in worlds(subset, bad, 0)}


def explain(pool, bad, target):
    rest = sorted(set(pool) - {target})
    full = options(pool, bad, target, rest)
    alone = options(pool, bad, target, ())
    if not full:
        raise ValueError("inconsistent evidence")
    assert full <= alone
    for size in range(len(rest) + 1):
        solutions = []
        for extra in combinations(rest, size):
            reduced = options(pool, bad, target, extra)
            assert full <= reduced
            if full == reduced:
                solutions.append(extra)
        if solutions:
            return alone, full, solutions
    raise AssertionError("the full set must suffice")


def run(notes, windows, out):
    items, spec, roads, texts = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out / "police")
    by_name = {item["id"]: i for i, item in items.items()}
    rows = []
    for row in csv_rows(out / "police/observations.csv"):
        cut = int(row["cut"])
        pool = domains(items, spec["anchors"], roads, cut)
        key = row["report"]
        alone, full, subsets = explain(pool, bad, by_name[key])
        assert len(full) == int(row["options"])
        assert (next(iter(full)) if len(full) == 1 else "") == row["choice"]
        rows.append(
            {
                "stage": row["stage"],
                "report": key,
                "cut": cut,
                "alone": len(alone),
                "full": len(full),
                "extra": len(subsets[0]),
                "sets": len(subsets),
                "smallest": " | ".join(
                    " ".join(items[k]["id"] for k in subset) for subset in subsets
                ),
            }
        )
    assert len(rows) == 36
    save(out / "police/support.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
