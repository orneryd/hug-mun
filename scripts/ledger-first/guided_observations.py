"""Exhaustive synthetic readings over the graph's remaining identity alternatives."""

import sys
from itertools import product
from pathlib import Path

from clauses import csv_rows
from focus_witness import separate
from measure import save
from reader import load


def agree(left, right, x, y):
    """Missing, nonunique and inconsistent observations authorize no new choice."""
    a, b = left.get(x, set()), right.get(y, set())
    return next(iter(a)) if len(a) == 1 and a == b else ""


def run(notes, out):
    anchors = load(notes / "temporal-agreement/map.json")["anchors"]
    trials = []
    for row in csv_rows(out / "observations.csv"):
        if int(row["options"]) <= 1:
            continue
        stage, report = row["stage"], row["report"]
        ids = {
            r["actual"]
            for r in csv_rows(out / "simulations.csv")
            if (r["stage"], r["report"]) == (stage, report)
        }
        tags = {}
        for v, tag, _, _, at in anchors:
            if v in ids and at <= int(row["cut"]):
                assert tags.setdefault(v, tag) == tag
        assert len(tags) == len(ids) == int(row["options"])
        positions = [int(i) for i in row["positions"].split()]
        if len(positions) < 2:
            raise ValueError("fewer than two separating observations")
        p, q = positions[:2]
        rows = [(v, None, tag) for v, tag in tags.items()]
        left, right = separate(rows, p), separate(rows, q)
        assert all(len(g) == 1 for g in (*left.values(), *right.values()))
        for actual in sorted(ids):
            tag = tags[actual]
            for x, y in product([*sorted(left), None], [*sorted(right), None]):
                value = agree(left, right, x, y)
                missing = x is None or y is None
                errors = int(x != tag[p - 1]) + int(y != tag[q - 1])
                if missing:
                    assert not value
                elif errors <= 1:
                    assert value == (actual if not errors else "")
                trials.append(
                    {
                        "stage": stage,
                        "report": report,
                        "condition": "missing" if missing else str(errors),
                        "right": int(value == actual),
                        "wrong": int(bool(value) and value != actual),
                        "withheld": int(not value),
                    }
                )
    summary = []
    for stage in ("arrival", "final"):
        for condition in ("0", "1", "2", "missing"):
            cases = [
                r for r in trials if (r["stage"], r["condition"]) == (stage, condition)
            ]
            summary.append(
                {
                    "stage": stage,
                    "condition": condition,
                    "cases": len(cases),
                    **{
                        k: sum(r[k] for r in cases)
                        for k in ("right", "wrong", "withheld")
                    },
                }
            )
    save(out / "two-fields.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
