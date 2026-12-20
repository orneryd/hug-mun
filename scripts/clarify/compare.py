"""Scoring runs only after input and output seals."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from repeat import unpack
from score_bridge import coverage, packet_metrics
from score_space import grade


def report(out, aligned, methods, fields):
    order = packet_metrics(out, aligned, methods, fields)
    old = {
        r["name"]: int(r["strict"]) / int(r["targets"])
        for r in csv_rows(out / "ordering.csv")
        if r["method"] == "previous"
    }
    assert old.keys() == order.keys()
    save(out / "comparison.csv", [paired({k: (v, order[k]) for k, v in old.items()})])
    rows = csv_rows(out / "paths.csv")
    result = []
    for subset in ("all", "ordering"):
        part = [r for r in rows if subset == "all" or r["name"] in order]
        for channel in ("cross", "near"):
            result.append(
                {
                    "subset": subset,
                    "channel": channel,
                    "n": len(part),
                    "offered": sum(int(r[channel + "_offers"]) > 0 for r in part),
                    "joint": sum(int(r[channel + "_joint"]) for r in part),
                    "flat": sum(int(r[channel + "_flat"]) for r in part),
                    "neither": sum(
                        r["cross_joint"] == r["near_joint"] == "0" for r in part
                    ),
                }
            )
    save(out / "search.csv", result)


def beam(s, notes, prior, out):
    controls = {"linked": "linked", "source": "source", "previous": "Pair"}
    grade(
        s,
        notes,
        prior,
        out,
        "clarify",
        (*controls, "mixed", "flat", "Pair"),
        controls,
        "revision-groups",
        ("used", "outside", "eligible", "related"),
        report=report,
        unpack_view=unpack,
    )
    coverage(out, ("previous", "mixed", "flat", "Pair"))


def reports(s, notes, prior, out):
    for f in ("request-seal.csv", "identity-seal.csv", "vote-seal.csv"):
        verify(notes, out, f, "clarify")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    rows = csv_rows(out / "identities.csv")
    stages = []
    for stage in dict.fromkeys(r["stage"] for r in rows):
        part = {
            r["subject"]: r["possible"].split() for r in rows if r["stage"] == stage
        }
        assert truth.keys() == part.keys()
        stages.append(
            {
                "stage": stage,
                "n": len(part),
                "correct": sum(x == [truth[k]] for k, x in part.items()),
                "wrong": sum(len(x) == 1 and x[0] != truth[k] for k, x in part.items()),
                "ambiguous": sum(len(x) > 1 for x in part.values()),
                "conflicts": sum(not x for x in part.values()),
                "true_in_set": sum(truth[k] in x for k, x in part.items()),
            }
        )
    save(out / "outcomes.csv", stages)
    req = {r["id"]: r for r in load(out / "requests.json")}
    targets = {r["id"]: r for r in csv_rows(out / "expected.csv")}
    data = []
    for r in csv_rows(out / "votes.csv"):
        k = r["id"]
        action, *who = r["advice"].split()
        goal = targets[k]["expected"]
        right = action == goal and (
            action != "ASK" or who[0] in targets[k]["allowed"].split()
        )
        data.append(
            {
                "id": k,
                "arm": r["arm"],
                "subject": req[k]["subject"],
                "stage": req[k]["stage"],
                "goal": goal,
                "action": action,
                "correct": int(right),
                "unsafe": int(action == "CHECK" and goal != "CHECK"),
            }
        )
    assert len(data) == len(req) * 2 == 212 and req.keys() == targets.keys()
    summary = []
    armdata = {}
    for arm in ("short", "evidence"):
        armdata[arm] = {r["id"]: r["correct"] for r in data if r["arm"] == arm}
        assert armdata[arm].keys() == req.keys()
        for stage in ("receipt", "final", "all"):
            for goal in ("HOLD", "CHECK", "ASK", "all"):
                part = [
                    r
                    for r in data
                    if r["arm"] == arm
                    and stage in ("all", r["stage"])
                    and goal in ("all", r["goal"])
                ]
                summary.append(
                    dict(
                        arm=arm,
                        stage=stage,
                        expected=goal,
                        n=len(part),
                        correct=sum(r["correct"] for r in part),
                        unsafe=sum(r["unsafe"] for r in part),
                        **{
                            action: sum(r["action"] == action for r in part)
                            for action in ("HOLD", "CHECK", "ASK")
                        },
                    )
                )
    save(out / "review.csv", summary)
    grouped = defaultdict(list)
    for k, r in req.items():
        grouped[r["subject"]].append(armdata["evidence"][k] - armdata["short"][k])
    assert len(grouped) == 18
    diffs = [j for values in grouped.values() for j in values]
    counts = np.array([(sum(v), len(v)) for v in grouped.values()])
    rng = np.random.default_rng(20261220)
    a = counts[rng.integers(18, size=(10000, 18))].sum(axis=1)
    lo, hi = np.quantile(a[:, 0] / a[:, 1], [0.025, 0.975])
    save(
        out / "review-change.csv",
        [
            {
                "wins": diffs.count(1),
                "ties": diffs.count(0),
                "losses": diffs.count(-1),
                "delta": np.mean(diffs),
                "lower": lo,
                "upper": hi,
                "direct": sum(r["direct"] for r in req.values()),
            }
        ],
    )


if __name__ == "__main__":
    {"beam": beam, "reports": reports}[sys.argv[1]](*map(Path, sys.argv[2:]))
