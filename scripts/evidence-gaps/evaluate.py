"""Evaluate only locked layouts against the existing source and order diagnostics."""

import sys
from pathlib import Path

from assess import check
from clauses import csv_rows
from grade_blend import compare
from grade_gaps import metrics
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from score_bridge import coverage
from score_space import grade

from acquire import ARMS, CONTROLS


def run(s, notes, budget, out):
    study = "evidence-gaps"
    verify(notes, out, "seal.csv", study)
    grade(
        s,
        notes,
        budget,
        out,
        study,
        (*CONTROLS, *ARMS),
        {k: k for k in CONTROLS},
        "chain-gaps",
        ("added", "removed"),
        report=compare,
        unpack_view=unpack,
    )
    methods = ("prior", "direct", *ARMS)
    coverage(out, methods)
    previous = None
    stats = []
    subset = set()
    for n, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = n.rsplit("-", 1)[0]
        if scope != previous:
            pages = load(out / "pack" / (scope + ".json"))
            previous = scope
        subset.add(n)
        cited = {k for g in groups for opt in g for k in opt}
        for m in methods:
            cost, _, view = unpack(bank, pages[n][m])
            assert cost <= 32000
            hit = metrics(groups, ref, {k: view[k] for k in cited & view.keys()})
            stats.append(
                {
                    "name": n,
                    "method": m,
                    "n": len(ref),
                    **hit,
                    "complete": int(hit["order"] == len(ref)),
                }
            )
    assert len(subset) == 200
    save(out / "timelines.csv", stats)
    check(out)
    paths = csv_rows(out / "paths.csv")
    runs = []
    for label, rows in (
        ("all", paths),
        ("ordering", [r for r in paths if r["name"] in subset]),
    ):
        runs.append(
            {
                "scope": label,
                "n": len(rows),
                **{
                    k: sum(int(r[k]) for r in rows)
                    for k in (
                        "pairs",
                        "guided",
                        "different",
                        "different_pick",
                        "requested",
                        "Pair_added",
                        "action",
                        "value",
                        "participant",
                        "revision",
                    )
                },
                "no_links": sum(int(r["pairs"]) == 0 for r in rows),
                "no_addition": sum(r["Pair_added"] == "0" for r in rows),
                "budget_reduced": sum(
                    int(r["Pair_added"]) < int(r["requested"]) for r in rows
                ),
            }
        )
    save(out / "search.csv", runs)
    evidence = csv_rows(out / "evidence.csv")
    counts = {}
    for m in methods:
        valid = [r for r in evidence if r["status"] == "valid" and r["method"] == m]
        assert len(valid) == 1444
        counts[m] = {
            col: {r["name"]: int(r[col]) for r in valid} for col in ("present", "full")
        }
        counts[m]["complete"] = {
            r["name"]: int(r["present"] == r["refs"]) for r in valid
        }
        counts[m]["intact"] = {r["name"]: int(r["full"] == r["refs"]) for r in valid}
        for col in ("order", "strict"):
            counts[m][col] = {
                r["name"]: r[col] / r["n"] for r in stats if r["method"] == m
            }
    tests = []
    for a, b in [("prior", m) for m in ARMS] + [(m, "Pair") for m in ARMS[:-1]]:
        for metric, x in counts[a].items():
            y = counts[b][metric]
            assert x.keys() == y.keys()
            pairs = {k: (x[k], y[k]) for k in x}
            if a == "prior" and metric == "present":
                assert all(u <= v for u, v in pairs.values())
            tests.append(
                {
                    "metric": metric,
                    "before": a,
                    "after": b,
                    "base": sum(x.values()),
                    "trial": sum(y.values()),
                    **paired(pairs),
                }
            )
    save(out / "comparisons.csv", tests)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
