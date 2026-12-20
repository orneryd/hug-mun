"""Sensitivity check with two separate reader contexts per question."""

import json
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from hint_duration import days
from measure import save
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS
from source_reader_score import outcome


def reconcile(a, b):
    if a is None:
        return b
    return a if b is None or a == b else None


def pairs(lab):
    values = {}
    for r in csv_rows(lab / "answer-decisions.csv"):
        if r["method"] == "qwen":
            values.setdefault(r["name"], {})[r["arm"]] = (
                None if r["strict"] == "U" else int(r["strict"])
            )
    assert len(values) == 200
    return {k: [v[a] for a in READERS] for k, v in values.items()}


def run(s, lab):
    expected = load(lab / "combined.json")
    merged = {k: reconcile(*v) for k, v in pairs(lab).items()}
    assert list(merged.values()) == expected
    totals = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", lab / "corrected"),
    ):
        for mode, parse, n in (("expanded", expanded, 150), ("narrow", days, 121)):
            c = Counter()
            for name, value in merged.items():
                scope, num = name.rsplit("-", 1)
                text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                target = parse(text)
                if target is not None:
                    c[outcome(str(value) if value is not None else "U", target)] += 1
            assert sum(c.values()) == n
            totals.append(
                {
                    "view": view,
                    "mode": mode,
                    "n": n,
                    **{k: c[k] for k in ("right", "wrong", "withheld")},
                }
            )
    save(lab / "reconciled.csv", totals)


if __name__ == "__main__":
    s, lab = map(Path, sys.argv[2:])
    if sys.argv[1] == "inputs":
        print(json.dumps(load(lab / "fragments.json")))
        print(json.dumps(list(pairs(lab).values())))
    elif sys.argv[1] == "score":
        run(s, lab)
    else:
        raise ValueError(sys.argv[1])
