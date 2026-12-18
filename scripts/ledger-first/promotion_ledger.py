"""Run the approval policy through a correction history for one effective slot."""

import sys
from datetime import date
from itertools import combinations
from pathlib import Path

from dual_graph import gate
from measure import save
from promotion import claim, record, request
from resolve_checks import answer
from resolve_questions import execute, plan


def snapshot(history, scope, subject, field, day, known, apply):
    # Identity and effective time are supplied by an authoritative caller.
    # Select all reports for that slot, including possible conflicts. Never
    # resolve object identity by matching text or comparing ranking scores.
    slot = sorted(
        [
            (x, a)
            for x, a in history
            if x["scope"] == scope
            and x["turn"] <= known
            and a["subject"] == subject
            and a["field"] == field
            and a["day"] == day
        ],
        key=lambda entry: entry[0]["turn"],
    )
    conflicts = [a for x, a in slot if a["basis"] == "exact" and a["explicitValue"]]
    candidates = list(combinations(slot, 2))
    accepted = apply([request(a, b, known, conflicts) for a, b in candidates])
    facts = [
        (x["source"], y["source"], a["value"])
        for ((x, a), (y, _)), result in zip(candidates, accepted, strict=True)
        if result[2]
    ]
    assert len({v for _, _, v in facts}) <= 1
    return facts[0] if facts else None


def intervals(history, scope, subject, field, day, cutoffs, apply):
    """Derive half-open recorded-time intervals, retaining prior evidence."""
    records = []
    current = None
    for known in sorted(set(cutoffs)):
        fact = snapshot(history, scope, subject, field, day, known, apply)
        if fact == current:
            continue
        if current:
            records[-1]["until"] = known
        current = fact
        if fact:
            first, second, value = fact
            records.append(
                {
                    "key": subject,
                    "source": first + "+" + second,
                    "kind": field,
                    "val": value,
                    "turn": known,
                    "until": 0,
                    "day": day,
                }
            )
    return records


def controlled(work, out):
    scope = "example"
    day = date(2026, 1, 1).toordinal()
    history = []

    def add(turn, text, value, until=None, subject="bike-1", basis="exact"):
        source = f"e{turn}.0"
        obs = record(scope, "red bike", source, turn, text, "red bike", True)
        assertion = claim(
            source,
            "status",
            "state",
            value,
            subject=subject,
            explicit=True,
            until=until,
            day=day,
            basis=basis,
        )
        history.append((obs, assertion))

    add(1, "My red bike is broken.", "broken", 7)
    add(2, "My red bike is broken!", "broken", 7)
    add(3, "The mechanic reports a broken red bike.", "broken", 7)
    add(4, "The other red bike is fixed.", "fixed", subject="bike-2")
    add(5, "The red bike was fixed.", "fixed", 6)
    # A withdrawal takes effect at 6. Both original reports retire at 7.
    add(7, "The shop has fixed my red bike.", "fixed")
    add(8, "I hope my red bike is fixed.", "fixed", basis="hope")
    add(9, "My red bike is now fixed.", "fixed")
    expected = [None, None, "broken", "broken", None, "broken", None, None, "fixed"]
    with gate("promotion") as apply:
        args = (scope, "bike-1", "status", day)
        changes = intervals(history, *args, range(1, 10), apply)
        assert [(r["turn"], r["until"]) for r in changes] == [(3, 5), (6, 7), (9, 0)]
        assert not snapshot(history, scope, "bike-2", "status", day, 9, apply)
        assert not snapshot(history, scope, "bike-1", "status", day - 1, 9, apply)
        # Re-reading earlier cutoffs with later reports excluded must agree.
        for k in range(1, 10):
            prior = [row for row in history if row[0]["turn"] <= k]
            assert snapshot(history, *args, k, apply) == snapshot(
                prior, *args, k, apply
            )
    with gate("questions") as translate:
        tasks = [
            plan(
                translate,
                'What was the status of "red bike" on 2026-01-01?',
                {"red bike": ["bike-1"]},
                known=k,
            )
            for k in range(1, 10)
        ]
    got = execute(
        work, scope=scope, entities={"bike-1": []}, claims=changes, tasks=tasks
    )["Rows"]
    rows = []
    for k, (task, db, target) in enumerate(zip(tasks, got, expected, strict=True), 1):
        value = answer(task, db, complete=True)
        assert value == target and len(db or []) == int(target is not None)
        rows.append(
            {
                "known": k,
                "expected": target or "unknown",
                "returned": value or "unknown",
                "support": db[0][1] if db else "",
            }
        )
    save(out / "correction.csv", rows)


if __name__ == "__main__":
    controlled(*map(Path, sys.argv[1:]))
