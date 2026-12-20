"""Score committed outputs after checking the decision replay and original baselines."""

import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from source_reader_score import outcome

ARMS = ("timeline", "linked", "calendar", "pointer", "strict")


def parity(lab):
    durations, controls = load(lab / "lean.json")
    reports = csv_rows(lab / "reports.csv")
    answers = csv_rows(lab / "answers.csv")
    assert len(durations) == len(answers) == 200 and len(reports) == len(controls) == 20
    assert durations == [
        [None if r[k] == "U" else int(r[k]) for k in ("pointer", "strict")]
        for r in answers
    ]
    assert controls == [int(r["strict"]) for r in reports]


def score(s, notes, lab, overlay, seal):
    assert sha(lab / "seal.csv") == sha(seal)
    for r in csv_rows(seal):
        assert sha(lab / r["file"]) == r["sha256"]
    parity(lab)
    old = notes / "temporal-source-links"
    assert sha(old / "predictions.csv") == csv_rows(old / "seal.csv")[0]["sha256"]
    readers = {
        (r["name"], r["arm"]): r["reply"] for r in csv_rows(old / "predictions.csv")
    }
    matches = {
        r["name"]: r["joint"]
        for r in csv_rows(notes / "temporal-attention-window/results/pair-hits.csv")
        if r["arm"] == "base"
    }
    answers = csv_rows(lab / "answers.csv")
    rows = []
    changes = []
    scores = []
    for view, source in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", overlay),
    ):
        for mode, parser, total in (("expanded", expanded, 150), ("strict", days, 121)):
            group = []
            for r in answers:
                n = r["name"]
                scope, num = n.rsplit("-", 1)
                text = load(source / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                label = parser(text)
                if label is None:
                    continue
                values = {
                    **r,
                    "timeline": readers[n, "timeline"],
                    "linked": readers[n, "linked"],
                }
                group.append(
                    {
                        "view": view,
                        "mode": mode,
                        "name": n,
                        "match": matches.get(n, ""),
                        **{a: outcome(values[a], label) for a in ARMS},
                    }
                )
            assert len(group) == total
            rows.extend(group)
            for arm in ARMS:
                c = Counter(x[arm] for x in group)
                assert not c["invalid"]
                scores.append(
                    {
                        "view": view,
                        "mode": mode,
                        "arm": arm,
                        "n": total,
                        "right": c["right"],
                        "wrong": c["wrong"],
                        "withheld": c["withheld"],
                        "matched_right": sum(
                            x[arm] == "right" and x["match"] == "1" for x in group
                        ),
                        "matched_wrong": sum(
                            x[arm] == "wrong" and x["match"] == "1" for x in group
                        ),
                    }
                )
            for before in ARMS[:-1]:
                for metric in ("right", "wrong"):
                    report = interval(
                        *[
                            {r["name"]: int(r[arm] == metric) for r in group}
                            for arm in (before, "strict")
                        ]
                    )
                    changes.append(
                        {
                            "view": view,
                            "mode": mode,
                            "before": before,
                            "after": "strict",
                            "metric": metric,
                            "added": report["wins"],
                            "removed": report["losses"],
                            "low_pp": report["low_pp"],
                            "high_pp": report["high_pp"],
                        }
                    )
    for r in csv_rows(old / "scores.csv"):
        if r["part"] == "all":
            match = next(
                x for x in scores if all(x[k] == r[k] for k in ("view", "mode", "arm"))
            )
            assert all(
                str(match[k]) == r[k]
                for k in ("right", "wrong", "withheld", "matched_right")
            )
    save(lab / "outcomes.csv", rows)
    save(lab / "scores.csv", scores)
    save(lab / "paired.csv", changes)
    reports = [
        {"cut": cut, **r}
        for cut in ("arrival", "final")
        for r in csv_rows(lab / "reports.csv")
    ]
    save(lab / "controls.csv", movement_counts(notes, reports, ["pointer", "strict"]))
    sizes = []
    for fiction in (False, True):
        panel = [
            r
            for r in csv_rows(lab / "pointers.csv")
            if r["name"].startswith("r") == fiction
        ]
        sizes.append(
            {
                "panel": "fiction" if fiction else "temporal",
                "n": len(panel),
                "invalid": sum(r["reply"] == "invalid" for r in panel),
                **{
                    f"{f}_{k}": round(fn(int(r[k]) for r in panel), 1)
                    for f, fn in (("mean", mean), ("max", max))
                    for k in ("chars", "tokens")
                },
            }
        )
    save(lab / "sizes.csv", sizes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
