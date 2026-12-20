"""Plan hypothetical exact follow-ups across all viable trips before reading any truth key."""

import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_graph import STUDY
from action_windows_tracks import compare
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from reader import load


def outcomes(case):
    clocks = sorted(k for k in case if k.endswith("_minute"))
    return [case[k] for k in sorted(case) if k.endswith("_vehicle")] + [
        compare(case[a], case[b]) for a, b in combinations(clocks, 2)
    ]


def ambiguous(targets, ids):
    return sum(len({targets[i][j] for i in ids}) > 1 for j in range(len(targets[0])))


def partition(cases, ids, key):
    parts = defaultdict(list)
    for i in ids:
        parts[cases[i][key]].append(i)
    return list(parts.values())


def choose(cases, targets, ids, policy):
    choices = []
    for k in sorted(cases[0]):
        parts = partition(cases, ids, k)
        if len(parts) == 1:
            continue
        scores = [ambiguous(targets, g) for g in parts]
        choices.append(
            (
                max(scores),
                sum(n * len(g) for n, g in zip(scores, parts, strict=True)),
                k,
                parts,
            )
        )
        if policy == "fixed":
            break
    return min(choices)[2:]


def run(notes, windows, lab):
    verify(notes, windows, "audit-seal.csv", STUDY)
    cases = load(windows / "possible.json")
    targets = list(map(outcomes, cases))
    assert len(cases) == 180 and all(len(t) == 171 for t in targets)
    rows = []
    with (lab / "clarify.jsonl").open("w") as f:
        for policy in ("fixed", "adaptive"):
            groups = [list(range(len(cases)))]
            for depth in range(7):
                next_groups = []
                for ids in groups:
                    n = ambiguous(targets, ids)
                    k, parts = choose(cases, targets, ids, policy) if n else ("", [ids])
                    rows.append(
                        {
                            "policy": policy,
                            "depth": depth,
                            "worlds": " ".join(map(str, ids)),
                            "unresolved": n,
                            "ask": k,
                        }
                    )
                    next_groups.extend(parts)
                    if k:
                        labels = [
                            sorted({c[k] for c in cases}).index(cases[i][k])
                            for i in ids
                        ]
                        for group in parts:
                            print(
                                json.dumps(
                                    [
                                        ids,
                                        [labels, [labels[ids.index(group[0])], group]],
                                    ]
                                ),
                                file=f,
                            )
                assert sorted(i for g in next_groups for i in g) == list(
                    range(len(cases))
                )
                groups = next_groups
    save(lab / "policy.csv", rows)


def score(notes, windows, lab):
    key = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    received = {
        r["id"]: int(r["received"])
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    }
    cases = load(windows / "possible.json")
    truth = {
        k + "_" + field: v
        for k, r in key.items()
        for field, v in (("vehicle", r["entity"]), ("minute", int(r["truth_minute"])))
    }
    idx = cases.index(truth) if truth in cases else None
    data = csv_rows(lab / "policy.csv")
    rows = []
    for policy in ("fixed", "adaptive"):
        for depth in range(7):
            group = [
                x for x in data if x["policy"] == policy and int(x["depth"]) == depth
            ]
            left = [int(x["unresolved"]) for x in group]
            actual = [x for x in group if idx in list(map(int, x["worlds"].split()))]
            rows.append(
                {
                    "policy": policy,
                    "depth": depth,
                    "branches": len(group),
                    "worst": max(left),
                    "best": min(left),
                    "uniform": round(
                        sum(
                            int(x["unresolved"]) * len(x["worlds"].split())
                            for x in group
                        )
                        / len(cases),
                        3,
                    ),
                    "simulated": actual[0]["unresolved"] if actual else "outside",
                    "next_field": actual[0]["ask"] if actual else "",
                }
            )
    save(lab / "followups.csv", rows)
    report = []
    for stage in ("arrival", "final"):
        for axis in ("receipt", "observed"):
            tally = []
            for x in csv_rows(windows / "revision-pairs.csv"):
                if x["policy"] != "visibility" or x["stage"] != stage:
                    continue
                a, b = x["a"], x["b"]
                ans = (
                    x["answer"]
                    if axis == "observed"
                    else str(compare(received[a], received[b]))
                )
                correct = str(compare(truth[a + "_minute"], truth[b + "_minute"]))
                tally.append(
                    "open" if ans == "U" else "right" if ans == correct else "wrong"
                )
            assert len(tally) == 153
            report.append(
                dict(
                    stage=stage,
                    axis=axis,
                    **{k: tally.count(k) for k in ("right", "wrong", "open")},
                )
            )
    save(lab / "clocks-audit.csv", report)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
