"""Synthetic controls. Dependency leaves are supplied, not mined from text."""

import sys
from collections import Counter
from datetime import date, timedelta
from itertools import product
from pathlib import Path

from history_records import Timeline
from measure import save
from support_paths import case, check, decide, leaf, outcome, path, scoped, summarize


def example():
    start = date(2024, 3, 4)
    log = Timeline("repair")
    reports = [
        "I recorded my repair duration as 2 days on March 4, 2024.",
        "Correction: I recorded my repair duration as 3 days on March 4, 2024, not 2 days.",
        "Correction: I recorded my repair duration as 4 days on March 4, 2024, not 2 days.",
        "Correction: I recorded my repair duration as 2 days on March 4, 2024, not 3 days.",
    ]
    for tick, text in enumerate(reports, 1):
        log.report(tick, text)
    (original,) = log.ledger
    edit, failed, reverse = log.events
    assert edit["SUPERSEDES"] == original and not failed["SUPERSEDES"]
    assert reverse["SUPERSEDES"] == edit["id"]
    ends = []
    for tick in range(1, 5):
        duration = log.read(original, tick)["value"]
        ends.append((start + timedelta(days=int(duration.split()[0]))).isoformat())
    assert ends == ["2024-03-06", "2024-03-07", "2024-03-07", "2024-03-06"]
    old, new, _, back = ends
    clock = leaf("start", "calendar")
    first, second, third = [
        leaf(k, "log") for k in (original, edit["id"], reverse["id"])
    ]
    prior = path(old, clock, first)
    updated = path(new, clock, second)
    restored = path(back, clock, third)
    receipt = path(old, leaf("paid", "shop"))
    same = leaf("summary", "log")
    other = leaf("note", "witness")
    for name, paths, expected in [
        ("withdraw", [], "review"),
        ("exact copy", [prior], "review"),
        ("same original", [path(old, same)], "review"),
        ("unknown origin", [path(old, leaf("x", ""))], "review"),
        ("missing premise", [path(old, other, ready=False)], "review"),
        ("shared premise", [path(old, other, same)], "review"),
        ("receipt", [receipt], "keep"),
        ("separate calculation", [path(old, other, leaf("clock", "watch"))], "keep"),
        ("unaffected clock reused", [path(old, clock, other)], "keep"),
        ("new finish", [updated], "recompute"),
        ("receipt versus new finish", [receipt, updated], "conflict"),
        ("repeated receipt", [receipt] * 5 + [updated], "conflict"),
        ("stale disagreement", [receipt, path(new, first)], "keep"),
    ]:
        yield name, case(old, [first], [prior, *paths]), expected
    unrelated = scoped(
        ("bike", "finish"),
        old,
        [first],
        [(("bike", "finish"), prior), (("car", "finish"), receipt)],
    )
    yield "unrelated subject excluded", unrelated, "review"
    # A refused edit never starts an invalidation. Replay the still-current value.
    assert log.read(original, 3)["value"] == log.read(original, 2)["value"]
    yield "failed edit", case(new, [], [updated]), "keep"
    yield (
        "reversal",
        case(new, [first, second], [prior, updated, restored]),
        "recompute",
    )
    yield (
        "receipt after reversal",
        case(old, [first, second], [prior, updated, restored, receipt]),
        "keep",
    )


def grid():
    a, b, c, d = leaf("1", "A"), leaf("2", "A"), leaf("3", "B"), leaf("4", "")
    variants = [
        path(v, *leaves, ready=ok)
        for v, leaves, ok in product(
            ["old", "new"],
            [[], [a], [b], [c], [d], [a, c], [b, c], [c, d]],
            [True, False],
        )
    ]
    for changed, x, y in product(([a], [a, c], [a, d]), variants, variants):
        t = case("old", changed, [x, y])
        assert decide(t) == decide(case("old", changed, [y, x, y]))
        yield t


def run(notes, lab):
    tests, rows = [], []
    for name, t, want in example():
        tests.append(t)
        r = outcome(t, want)
        rows.append({"group": "controlled", "name": name, **r})
    check(tests)
    combos = list(grid())
    check(combos)
    counts = Counter(decide(t) for t in combos)
    save(notes / "controls.csv", rows)
    save(notes / "controlled-scores.csv", list(summarize(rows, "group")))
    save(
        notes / "grid.csv",
        [{"decision": k, "count": v} for k, v in sorted(counts.items())],
    )
    (notes / "support.txt").write_bytes((lab / "build/support.txt").read_bytes())
    print("controls", len(tests), "grid", len(combos), counts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
