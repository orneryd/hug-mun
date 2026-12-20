"""Offline scoring only. Outcomes cannot affect candidates or calendar hypotheses."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from source_reader_score import outcome

POLICIES = ("baseline", "anchored", "same_year")


def police(notes, lab):
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    cases = csv_rows(lab / "police.csv")
    save(
        lab / "movement.csv",
        movement_counts(notes, [r for r in cases if r["mode"] == "explicit"], ["move"]),
    )
    rows = []
    for cut in ("arrival", "final"):
        for mode in ("explicit", "bounded"):
            c = Counter()
            for x in cases:
                if x["cut"] != cut or x["mode"] != mode:
                    continue
                y = key[x["report"]]
                if y["origin"] != y["id"]:
                    assert (
                        x["reason"] == "relay"
                        and x["minute"] == "U"
                        and x["vehicle"] == "0"
                    )
                    c["relays"] += 1
                    continue
                c["n"] += 1
                v = (
                    "correct"
                    if "v" + x["vehicle"] == y["entity"]
                    else "wrong"
                    if int(x["vehicle"])
                    else x["status"]
                )
                c[v] += 1
                c["withheld"] += x["vehicle"] == "0"
                t = outcome(x["minute"], int(y["truth_minute"]))
                c["time_" + t] += 1
                c["time_conflict"] += x["reason"] == "conflict"
                if x["vehicle"] != "0" and x["minute"] != "U":
                    c[
                        "joint_right"
                        if v == "correct" and t == "right"
                        else "joint_wrong"
                    ] += 1
            assert c["n"] == 18 and c["relays"] == 2
            rows.append(
                {
                    "cut": cut,
                    "mode": mode,
                    **{
                        k: c[k]
                        for k in [
                            "n",
                            "relays",
                            "correct",
                            "wrong",
                            "ambiguous",
                            "unknown",
                            "conflict",
                            "withheld",
                            "time_right",
                            "time_wrong",
                            "time_withheld",
                            "time_conflict",
                            "joint_right",
                            "joint_wrong",
                        ]
                    },
                }
            )
    save(lab / "clocks.csv", rows)


def score(s, notes, prior, lab):
    assert sha(lab / "seal.csv") == sha(notes / "temporal-event-year/seal.csv")
    for x in csv_rows(lab / "seal.csv"):
        assert sha(lab / x["file"]) == x["sha256"]
    police(notes, lab)
    predictions = csv_rows(lab / "predictions.csv")
    sides = csv_rows(lab / "endpoints.csv")
    hits = {
        (x["name"], x["arm"]): x for x in csv_rows(notes / STUDY / "answer-hits.csv")
    }
    control = {
        (x["view"], x["mode"], x["name"], x["arm"], x["method"]): x["checked"]
        for x in csv_rows(notes / STUDY / "answer-results.csv")
    }
    matching = []
    counts = []
    changed = []
    opportunities = []
    for arm in READERS:
        for method in ("qwen", "first"):
            panel = [
                x for x in predictions if x["arm"] == arm and x["method"] == method
            ]
            assert len(panel) == 200
            mapped = {
                x["name"]: int(hits[x["name"], arm][method])
                for x in panel
                if (x["name"], arm) in hits
            }
            assert len(mapped) == 195
            missing = [
                r
                for r in sides
                if r["arm"] == arm and r["method"] == method and r["prior"] == "year"
            ]
            for label, subset in (
                ("all", missing),
                ("matched", [r for r in missing if mapped.get(r["name"])]),
            ):
                opportunities.append(
                    {
                        "arm": arm,
                        "method": method,
                        "group": label,
                        "missing": len(subset),
                        **{
                            k: sum(int(x[k]) > 0 for x in subset)
                            for k in ("full", "day", "related", "exact", "conflict")
                        },
                        **{
                            k: sum(x["state"] == k for x in subset)
                            for k in ("role", "uncertain", "partial", "anchored")
                        },
                    }
                )
            matching.append(
                {
                    "arm": arm,
                    "method": method,
                    "selected": sum(mapped.values()),
                    **{
                        p: sum(mapped.get(x["name"], 0) for x in panel if x[p] != "U")
                        for p in POLICIES
                    },
                    "disagree": sum(int(x["distinct"]) > 1 for x in panel),
                }
            )
            for view, root in (
                ("original", s / "beam-full-2026-12-17/data"),
                ("corrected-v1", prior / "corrected"),
            ):
                for mode, parse, n in (
                    ("expanded", expanded, 150),
                    ("narrow", days, 121),
                ):
                    outcomes = {p: {} for p in POLICIES}
                    base = {"view": view, "mode": mode, "arm": arm, "method": method}
                    for x in panel:
                        name = x["name"]
                        scope, num = name.rsplit("-", 1)
                        text = load(root / scope / "rubrics.json")[
                            "temporal_reasoning"
                        ][int(num) - 1]["rubric"][0]
                        expected = parse(text)
                        if expected is None:
                            continue
                        for p in POLICIES:
                            outcomes[p][name] = outcome(x[p], expected)
                        assert (
                            control.pop((view, mode, name, arm, method))
                            == outcomes["baseline"][name]
                        )
                        if x["same_year"] != x["baseline"]:
                            changed.append(
                                {
                                    **base,
                                    "name": name,
                                    "matched": mapped.get(name, "NA"),
                                    **{p: outcomes[p][name] for p in POLICIES},
                                }
                            )
                    for p, scores in outcomes.items():
                        c = Counter(scores.values())
                        assert sum(c.values()) == n
                        pair = interval(
                            {
                                k: int(v == "right")
                                for k, v in outcomes["baseline"].items()
                            },
                            {k: int(v == "right") for k, v in scores.items()},
                        )
                        counts.append(
                            {
                                **base,
                                "policy": p,
                                **{k: c[k] for k in ("right", "wrong", "withheld")},
                                "matched_right": sum(
                                    v == "right" and bool(mapped.get(k))
                                    for k, v in scores.items()
                                ),
                                **pair,
                            }
                        )
    assert not control
    save(lab / "opportunities.csv", opportunities)
    save(lab / "matches.csv", matching)
    save(lab / "scores.csv", counts)
    if changed:
        save(lab / "changed.csv", changed)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
