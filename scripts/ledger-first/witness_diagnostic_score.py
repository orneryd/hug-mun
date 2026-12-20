"""Size the prompt effect and calculate a feasibility ceiling, without changing the gate."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save


def score(study, lab):
    prior = csv_rows(study / "pointers.csv")[:20]
    variants = csv_rows(lab / "examples.csv")
    sample = {r["name"] for r in prior}
    assert len(variants) == 40
    counts = []
    for arm in ("four", "seven", "none"):
        rows = prior if arm == "four" else [r for r in variants if r["arm"] == arm]
        assert len(rows) == 20 and {r["name"] for r in rows} == sample
        answers = [r["reply"] for r in rows]
        counts.append(
            {
                "arm": arm,
                "n": len(rows),
                "four_example": answers.count("O4/1 U"),
                "seven_example": answers.count("O7/1 U"),
                "invalid": answers.count("invalid"),
                "left_u": sum(a.startswith("U ") for a in answers),
                "right_u": sum(a.endswith(" U") for a in answers),
            }
        )
    save(lab / "copies.csv", counts)
    bound = csv_rows(lab / "bound.csv")
    possible = {r["name"] for r in bound if int(r["possible"])}
    assert len(bound) == 200
    totals = []
    for view in ("original", "corrected-v1"):
        for mode in ("expanded", "strict"):
            group = [
                r
                for r in csv_rows(study / "outcomes.csv")
                if r["view"] == view and r["mode"] == mode
            ]
            selected = [r for r in group if r["name"] in possible]
            assert all(r["calendar"] in ("right", "wrong") for r in selected)
            totals.append(
                {
                    "view": view,
                    "mode": mode,
                    "n": len(group),
                    "dated": sum(r["calendar"] != "withheld" for r in group),
                    "possible": len(selected),
                    "right": sum(r["calendar"] == "right" for r in selected),
                    "wrong": sum(r["calendar"] == "wrong" for r in selected),
                    "withheld": len(group) - len(selected),
                }
            )
    save(lab / "ceiling.csv", totals)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
