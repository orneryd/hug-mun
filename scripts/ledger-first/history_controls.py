"""Synthetic cases and interleaved distractors, separate from native evaluation."""

import sys
from pathlib import Path

from clauses import csv_rows
from history_records import Timeline
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from referent_ingest import answers


def check(trials, readings):
    assert trials and readings
    assert proof("HistoryGate", [c for c, _ in trials]) == [v for _, v in trials]
    assert proof("Referents", readings) == [answers(c) for c in readings]
    print("gate", len(trials), "histories", len(readings))


def controls(notes):
    rows = []
    trials = []
    readings = []
    for name, script, want, targets in load(notes / "controls.json"):
        for local in (True, False):
            t = Timeline("fixture", local)
            views = []
            for i, text in enumerate(script, 1):
                t.report(i, text)
                views.append([t.read(k, i) for k in t.ledger])
            ids = list(t.ledger)
            applied = [
                ids.index(e["CORRECTS"]) + 1 if e["CORRECTS"] else 0 for e in t.events
            ]
            values = [t.read(k, len(script))["value"] for k in ids]
            stable = all(
                view == [t.read(k, i) for k in ids[: len(view)]]
                for i, view in enumerate(views, 1)
            )
            ok = values == want and targets == applied and stable
            rows.append(
                {
                    "name": name,
                    "arm": "previous" if local else "history",
                    "values": "|".join(values),
                    "targets": " ".join(map(str, applied)),
                    "stable": int(stable),
                    "correct": int(ok),
                }
            )
            trials.extend(t.trials)
            readings.extend(r["case"] for r in t.ledger.values())
            if not local and not ok:
                print(name, values, applied)
    save(notes / "controls.csv", rows)
    check(trials, readings)
    for arm in ("previous", "history"):
        print(arm, sum(r["correct"] for r in rows if r["arm"] == arm))


def challenge(scope, raw, local):
    t = Timeline(scope, local)
    t.report(1, "I rated my studio acoustics as fair on February 27, 2024.")
    t.report(2, "I rated my studio acoustics as excellent on March 4, 2024.")
    first, second = list(t.ledger)
    for i, (_, text) in enumerate(raw, 3):
        t.report(i, text)
    start = t.previous
    for j, text in enumerate(
        [
            "Correction: I rated my studio acoustics as poor on February 27, 2024, not fair because I checked my notes.",
            "Correction: I rated my studio acoustics as good on February 27, 2024, not fair.",
            "Correction: I rated my studio acoustics as fair on February 27, 2024, not poor.",
            "Correction: I rated my studio acoustics as good, not fair.",
        ],
        1,
    ):
        t.report(start + j, text)
    k = t.ledger[first]["key"]
    d1, d2 = t.ledger[first]["day"], t.ledger[second]["day"]
    effects = [e for e in t.events if e["turn"] > start]
    cuts = range(start, start + 5)
    earlier = [t.state(k, d1, c) for c in cuts]
    later = [t.state(k, d2, c) for c in cuts]
    traces = [t.read(first, c)["changes"] for c in cuts]
    target = [e["CORRECTS"] for e in effects]
    pointers = [e["SUPERSEDES"] for e in effects]
    valid = target == [first, None, first, None] and pointers == [
        first,
        None,
        effects[0]["id"],
        None,
    ]
    trace = (
        [len(x) for x in traces] == [0, 1, 1, 2, 2]
        and traces[1][0]["reason"] == "I checked my notes"
        and traces[-1][1]["reason"] is None
    )
    correct = (
        earlier == ["fair", "poor", "poor", "fair", "fair"]
        and later == ["excellent"] * 5
        and valid
        and trace
    )
    # Charge both original observations and all four reports, including vetoes.
    text = "\n".join(
        [t.ledger[k]["source"] for k in (first, second)]
        + [e["source"] for e in effects]
    )
    assert len(text) <= 16000
    record = {
        "scope": scope,
        "arm": "previous" if local else "history",
        "intervening": len(raw),
        "accepted": sum(bool(x) for x in target),
        "false_writes": sum(
            x is not None and x != w
            for x, w in zip(target, [first, None, first, None], strict=True)
        ),
        "earlier": " ".join(str(x) for x in earlier),
        "latest": int(later == ["excellent"] * 5),
        "trace": int(trace),
        "pointers": int(valid),
        "correct": int(correct),
        "chars": len(text),
        "hash": digest(text),
    }
    return record, t.trials, [r["case"] for r in t.ledger.values()]


def overlay(f, prior, notes):
    rows = []
    trials = []
    readings = []
    for inv in csv_rows(prior / "inventory.csv"):
        path = f / "inputs" / (inv["scope"] + ".json")
        assert sha(path) == inv["input"]
        raw = load(path)
        for local in (True, False):
            out, cases, logs = challenge(inv["scope"], raw, local)
            rows.append(out)
            trials.extend(cases)
            readings.extend(logs)
    assert len(rows) == 200
    check(trials, readings)
    save(notes / "challenge.csv", rows)
    for arm in ("previous", "history"):
        print(
            arm,
            {
                k: sum(r[k] for r in rows if r["arm"] == arm)
                for k in ("correct", "accepted", "false_writes")
            },
        )


if __name__ == "__main__":
    {"controls": controls, "overlay": overlay}[sys.argv[1]](*map(Path, sys.argv[2:]))
