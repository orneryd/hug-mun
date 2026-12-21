"""Require the frozen controls and every eligible direction to agree across replays."""

import csv
import sys
from pathlib import Path


def table(path, *keys):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    result = {tuple(item[k] for k in keys): item for item in rows}
    assert len(result) == len(rows)
    return result


def check(base, old, trial, follow):
    for file, dims in (
        ("sources", "group"),
        ("details", "version metric"),
        ("access", ""),
    ):
        keys = ["percent", "arm", *dims.split()]
        expected = table(base / (file + ".csv"), *keys)
        for run in (old, trial):
            observed = table(run / (file + ".csv"), *keys)
            frozen = [k for k in expected if k[1] in ("wide", "size")]
            assert frozen
            for k in frozen:
                assert expected[k] == observed[k], (file, k)
    historical = table(base / "incidents.csv", "stage", "cap", "arm")
    for run in (old, trial):
        for k, v in table(run / "incidents.csv", "stage", "cap", "arm").items():
            copy = historical[(*k[:2], "wide" if k[2] == "wide" else "size")]
            assert {**copy, "arm": k[2]} == v
    t = table(trial / "sources.csv", "percent", "arm", "group")
    for run in (old, trial):
        actual = table(run / "sources.csv", "percent", "arm", "group")
        for k, row in table(run / "reach.csv", "percent", "group").items():
            first = actual[k[0], "wide", k[1]]
            last = actual[k[0], "extended", k[1]]
            assert int(first["missed_replies"]) == int(row["missing_replies"])
            assert (
                int(row["direct"])
                <= int(row["extended"])
                <= int(row["expanded"])
                <= int(row["linked"])
            )
            assert int(last["got"]) - int(first["got"]) == int(row["recovered"]) - int(
                row["losses"]
            )
    for (p, group), row in table(trial / "bounds.csv", "percent", "group").items():
        src = t[p, "wide", group]
        assert row["baseline"] == src["complete"] and row["n"] == src["n"]
        assert int(row["union"]) + int(row["unseen_user_sets"]) + int(
            row["unseen_reply_only_sets"]
        ) == int(src["n"])
    for (arm, group), row in table(follow / "sources.csv", "arm", "group").items():
        base50 = t["50", "wide", group]
        assert int(row["complete"]) >= int(base50["complete"])
        assert row["required"] == base50["needed"] and int(row["found"]) >= int(
            base50["got"]
        )
        if arm == "baseline":
            assert (
                row["complete"] == base50["complete"] and row["found"] == base50["got"]
            )
    for (arm, v, m), r in table(
        follow / "details.csv", "arm", "version", "metric"
    ).items():
        prior = table(trial / "details.csv", "percent", "arm", "version", "metric")[
            "50", "wide", v, m
        ]
        for key in ("n", "targets"):
            assert prior[key] == r[key]
        for key in ("complete", "found"):
            assert int(prior[key]) <= int(r[key])
            if arm == "baseline":
                assert prior[key] == r[key]
    print(
        "Source sets, controls, budgets, directions, bounds and rubric panels reconciled."
    )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
