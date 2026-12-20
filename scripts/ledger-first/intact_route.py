"""Reuse frozen speaker decisions and compare the resulting single-packet choices."""

import sys
from pathlib import Path

from clauses import csv_rows
from guided_events import STUDY as PREVIOUS
from guided_route import time_first
from intact import STUDY
from intact_score import paired
from layout_audit import compare
from measure import save, sha
from reader import load

POLICIES = ("paired", "linked", "switch_opening", "switch_linked")


def route(s, notes, out):
    choices = []
    prior = {
        r["name"]: r["time_first"] for r in csv_rows(notes / PREVIOUS / "routes.csv")
    }
    for file in sorted((out / "pack").glob("*.json")):
        data = load(s / "beam-m3-2026-12-17/data" / file.stem / "blind.json")
        for i, item in enumerate(data, 1):
            name = f"{file.stem}-{i}"
            action = time_first(item["question"])
            assert action == prior.pop(name)
            choices.append({"name": name, "timeline": int(action == "opening")})
    assert len(choices) == 2000 and not prior
    save(out / "switch.csv", choices)


def score(notes, out):
    assert sha(out / "switch.csv") == sha(notes / STUDY / "switch.csv")
    choices = {r["name"]: int(r["timeline"]) for r in csv_rows(out / "switch.csv")}
    replies = notes / PREVIOUS / "replies"
    case = {
        r["name"]: r
        for r in csv_rows(replies / "role-cases.csv")
        if r["method"] == "paired"
    }
    assert len(case) == 1733
    events = {
        (r["name"], r["method"]): r
        for d in (out, replies)
        for r in csv_rows(d / "ordering.csv")
    }
    evidence = {(r["name"], r["method"]): r for r in csv_rows(out / "evidence.csv")}
    categories = sorted({r["category"] for r in case.values()})
    counts = []
    effects = []
    for policy in POLICIES:
        actions = {
            k: (
                policy.removeprefix("switch_")
                if flag or not policy.startswith("switch_")
                else "paired"
            )
            for k, flag in choices.items()
        }
        results = {}
        for k, r in case.items():
            m = actions[k]
            v = evidence[k, "linked" if m == "paired" else m]
            assert (r["category"], r["source"]) == (v["category"], v["status"])
            before = bool(int(r["complete"]))
            after = (
                before
                if m == "paired"
                else v["status"] == "valid" and v["refs"] == v["present"]
            )
            results[k] = (before, after)
        for category in [*categories, "all"]:
            group = [
                k
                for k, row in case.items()
                if category == "all" or row["category"] == category
            ]
            row = {"policy": policy, "category": category}
            for source in ("valid", "nonuser"):
                names = [k for k in group if case[k]["source"] == source]
                row[source] = len(names)
                row[source + "_complete"] = sum(results[k][1] for k in names)
            counts.append(row)
        strict = {}
        total = 0
        for k, m in actions.items():
            if (k, "paired") in events:
                a, b = events[k, "paired"], events[k, m]
                assert a["targets"] == b["targets"]
                n = int(b["targets"])
                strict[k] = (int(a["strict"]) / n, int(b["strict"]) / n)
                total += int(b["strict"])
        assert len(strict) == 200
        for metric, stats in (
            ("citations", paired(results)),
            ("strict", compare(strict)),
        ):
            effects.append(
                {
                    "policy": policy,
                    "metric": metric,
                    "replies": list(actions.values()).count("paired"),
                    "hits": sum(x[1] for x in results.values())
                    if metric == "citations"
                    else total,
                    **{k: stats[k] for k in ("wins", "ties", "losses", "delta")},
                    "low": stats["low" if metric == "citations" else "lower"],
                    "high": stats["high" if metric == "citations" else "upper"],
                }
            )
    save(out / "roles.csv", counts)
    save(out / "effects.csv", effects)


if __name__ == "__main__":
    {"route": route, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
