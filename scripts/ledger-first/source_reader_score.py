"""Offline exact numeric scores after the paired answer seal."""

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
from source_reader import ARMS, packets


def outcome(reply, expected):
    if reply == "invalid":
        return "invalid"
    if reply == "U":
        return "withheld"
    return "right" if int(reply) == expected else "wrong"


def summarize(rows, view, mode):
    out = []
    for part, group in (
        ("all", rows),
        ("dated", [r for r in rows if r["dated"]]),
        ("incomplete", [r for r in rows if not r["dated"]]),
    ):
        for a in ARMS:
            counts = Counter(r[a] for r in group)
            out.append(
                {
                    "view": view,
                    "mode": mode,
                    "part": part,
                    "arm": a,
                    "n": len(group),
                    "right": counts["right"],
                    "wrong": counts["wrong"],
                    "withheld": counts["withheld"],
                    "invalid": counts["invalid"],
                    "matched_right": sum(
                        r[a] == "right" and r["match"] == "1" for r in group
                    ),
                    "unmatched_right": sum(
                        r[a] == "right" and r["match"] == "0" for r in group
                    ),
                    "unmapped_right": sum(
                        r[a] == "right" and r["match"] == "" for r in group
                    ),
                }
            )
    return out


def read(lab, seal):
    path = lab / "predictions.csv"
    assert csv_rows(seal) == [{"file": "predictions.csv", "sha256": sha(path)}]
    inputs = {(r["name"], r["arm"]): r["request"] for r in csv_rows(lab / "inputs.csv")}
    raw = csv_rows(path)
    assert len(raw) == len(inputs) == 440
    assert {(r["name"], r["arm"]): r["request"] for r in raw} == inputs
    assert all(0 < int(r["chars"]) <= 16000 for r in raw)
    return raw


def score(s, notes, lab, overlay, seal):
    raw = read(lab, seal)
    replies = {(r["name"], r["arm"]): r["reply"] for r in raw}
    mapped = {
        r["name"]: r["joint"]
        for r in csv_rows(notes / "temporal-attention-window/results/pair-hits.csv")
        if r["arm"] == "base"
    }
    assert len(mapped) == 195
    flags = {
        n: data["candidate_elapsed_days"] is not None
        for n, data, _, control in packets(s, notes)
        if not control
    }
    table = []
    paired = []
    outcomes = []
    for view, base in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", overlay),
    ):
        for mode, parse, total in (("expanded", expanded, 150), ("strict", days, 121)):
            rows = []
            for n, dated in flags.items():
                scope, num = n.rsplit("-", 1)
                label = load(base / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                target = parse(label)
                if target is not None:
                    rows.append(
                        dict(
                            view=view,
                            mode=mode,
                            name=n,
                            dated=int(dated),
                            match=mapped.get(n, ""),
                            **{a: outcome(replies[n, a], target) for a in ARMS},
                        )
                    )
            assert len(rows) == total
            table.extend(summarize(rows, view, mode))
            for metric in ("right", "wrong"):
                results = [{r["name"]: int(r[a] == metric) for r in rows} for a in ARMS]
                report = interval(*results)
                paired.append(
                    dict(
                        view=view,
                        mode=mode,
                        metric=metric,
                        **{k: report[k] for k in ("n", "low_pp", "high_pp")},
                        gained=report["wins"],
                        lost=report["losses"],
                    )
                )
            outcomes.extend(rows)
    save(lab / "scores.csv", table)
    save(lab / "outcomes.csv", outcomes)
    save(lab / "paired.csv", paired)
    sizes = []
    for group in ("temporal", "fiction"):
        for a in ARMS:
            panel = [
                r
                for r in raw
                if r["arm"] == a and (r["name"] in flags) == (group == "temporal")
            ]
            sizes.append(
                dict(
                    panel=group,
                    arm=a,
                    n=len(panel),
                    invalid=sum(r["reply"] == "invalid" for r in panel),
                    **{
                        f"{metric}_{key}": round(fn(int(r[key]) for r in panel), 1)
                        for metric, fn in (("mean", mean), ("max", max))
                        for key in ("chars", "tokens")
                    },
                )
            )
    save(lab / "sizes.csv", sizes)
    controls = []
    for cut in ("arrival", "final"):
        for r in csv_rows(notes / "temporal-agreement/reports.csv"):
            rid = r["id"]
            codes = {a: replies[rid, a] for a in ARMS}
            assert all(c in ("1", "2", "3", "U") for c in codes.values())
            controls.append(
                dict(
                    report=rid,
                    cut=cut,
                    **{a: 0 if c == "U" else int(c) for a, c in codes.items()},
                )
            )
    save(lab / "controls.csv", movement_counts(notes, controls, ARMS))


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
