"""Recheck conclusions that depend on a superseded version. Controlled data only."""

import sys
from collections import Counter, defaultdict, deque
from itertools import permutations, product
from pathlib import Path

from history_records import Timeline
from measure import save
from neighbor_trial import proof
from reader import digest


def classify(test):
    """2 blocks reuse, 1 requires review, 0 is unaffected, None means incomplete."""
    adj = defaultdict(list)
    nodes = test["nodes"]
    domain = set(nodes)
    if len(nodes) != len(domain) or not set(test["seeds"]) <= domain:
        return None
    for edge in test["edges"]:
        if not {edge["src"], edge["dst"]} <= domain:
            return None
        adj[edge["src"]].append((edge["dst"], edge["hard"]))
    result = {}
    todo = deque((i, 2) for i in test["seeds"])
    while todo:
        x, severity = todo.popleft()
        if severity <= result.get(x, 0):
            continue
        if x not in result and len(result) >= test["cap"]:
            return None
        result[x] = severity
        for y, hard in adj[x]:
            todo.append((y, severity if hard else 1))
    return [result.get(i, 0) for i in nodes]


def example():
    t = Timeline("demo")
    events = [
        "I rated my studio acoustics as fair on February 27, 2024.",
        "I rated my studio acoustics as excellent on March 4, 2024.",
        "Correction: I rated my studio acoustics as poor on February 27, 2024, not fair.",
        "Correction: I rated my studio acoustics as good on February 27, 2024, not fair.",
        "Correction: I rated my studio acoustics as fair on February 27, 2024, not poor.",
    ]
    for i, s in enumerate(events, 1):
        t.report(i, s)
    original, later = list(t.ledger)
    a, rejected, b = t.events
    assert (
        a["SUPERSEDES"] == original
        and not rejected["SUPERSEDES"]
        and b["SUPERSEDES"] == a["id"]
    )
    # Dependency direction goes from a specific version to its consumers.
    keys = [
        original,
        "first summary",
        "first comparison",
        "first suggestion",
        later,
        a["id"],
        "replacement summary",
        "replacement comparison",
        b["id"],
    ]
    edges = [
        {"src": i, "dst": j, "hard": h}
        for i, j, h in [
            (0, 1, True),
            (1, 2, False),
            (2, 3, True),
            (4, 2, False),
            (5, 6, True),
            (6, 7, False),
            (4, 7, False),
        ]
    ]
    rows = []
    tests = []
    for event, expected in zip(
        t.events,
        [[2, 2, 1, 1, 0, 0, 0, 0, 0], [0] * 9, [0, 0, 0, 0, 0, 2, 2, 1, 0]],
        strict=True,
    ):
        seed = event["SUPERSEDES"]
        case = {
            "nodes": list(range(len(keys))),
            "edges": edges,
            "seeds": [keys.index(seed)] if seed else [],
            "cap": len(keys),
        }
        assert classify(case) == expected
        tests.append(case)
        turn = event["turn"]
        rows.append(
            {
                "report": turn,
                "prior_value": t.read(original, turn - 1)["value"],
                "revised": t.read(original, turn)["value"],
                "later_value": t.read(later, turn)["value"],
                "accepted": int(bool(seed)),
                "blocked": expected.count(2),
                "recheck": expected.count(1),
                "unaffected": expected.count(0),
                "case_hash": digest(case),
            }
        )
    limit = tests[0] | {"cap": 3}
    assert classify(limit) is None
    tests.append(limit)
    return tests, rows


def check(notes, lab):
    tests, rows = example()
    assert proof("Recheck", tests) == [classify(t) for t in tests]
    save(notes / "cascade.csv", rows)
    pairs = list(permutations(range(3), 2))
    outcomes = Counter()
    batch = []
    for modes in product(range(3), repeat=len(pairs)):
        edges = [
            {"src": i, "dst": j, "hard": m == 2}
            for (i, j), m in zip(pairs, modes, strict=True)
            if m
        ]
        for mask in range(8):
            seeds = [i for i in range(3) if mask & (1 << i)]
            task = {"nodes": [0, 1, 2], "seeds": seeds, "edges": edges, "cap": 3}
            result = classify(task)
            assert result == classify(task | {"edges": list(reversed(edges))})
            total = sum(bool(x) for x in result)
            for cap in (2, 3):
                case = task | {"cap": cap}
                expected = result if total <= cap else None
                assert classify(case) == expected
                batch.append(case)
                outcomes[cap, expected is None] += 1
        if len(batch) >= 2000:
            assert proof("Recheck", batch) == [classify(t) for t in batch]
            batch = []
    if batch:
        assert proof("Recheck", batch) == [classify(t) for t in batch]
    save(
        notes / "graph-grid.csv",
        [
            {"cap": k, "complete": outcomes[k, False], "withheld": outcomes[k, True]}
            for k in (2, 3)
        ],
    )
    for filename in ("recheck.txt", "history-gate.txt"):
        (notes / filename).write_bytes((lab / "build" / filename).read_bytes())
    print(outcomes, "checked", sum(outcomes.values()))


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
