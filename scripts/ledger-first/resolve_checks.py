"""End-to-end fixtures, including the post-query checks outside Lean."""

import sys
from datetime import date
from pathlib import Path

from dual_graph import gate
from resolve_questions import execute, plan


def answer(task, rows, *, complete):
    # Completeness here is a fixture assumption, never inferred from a hit.
    if not complete or not rows:
        return None
    kind = task["kind"]
    if kind == "milestone":
        days = {r[0]: r[2] for r in rows}
        if len(rows) != 2 or set(days) != set(task["keys"]):
            return None
        a, b = task["keys"]
        return abs(days[b] - days[a])
    if kind == "status":
        values = {r[4] for r in rows if r[2] == rows[-1][2]}
        return values.pop() if len(values) == 1 else None
    if kind == "return":
        return rows[0][2] if len(rows) == 1 else None
    if kind == "report" and len(rows[0]) == 1:
        return rows[0][0]
    return [r[4] for r in rows]


def check(work):
    day = date(2024, 3, 1).toordinal()
    claims = []

    def add(k, t, v, d=0, u=0, key="one"):
        claims.append(
            {
                "key": key,
                "kind": k,
                "source": str(len(claims)),
                "turn": t,
                "val": v,
                "day": d,
                "until": u,
            }
        )

    add("event", 1, "later", day + 1)
    add("event", 3, "earlier", day)
    add("report", 3, "earlier")
    add("report", 1, "later")
    add("report", 1, "detail")
    add("status", 1, "broken", day, 4)
    add("status", 4, "new", day)
    add("status", 4, "working", day + 2)
    add("status", 5, "broken", day + 2)
    add("return", 2, "unknown")
    add("return", 3, "returned", day)
    add("return", 4, "again", day + 4)
    add("milestone", 1, "start", day)
    add("milestone", 2, "end", day + 5, key="two")
    add("milestone", 3, "conflict", day + 8, key="two")
    add("cause", 3, "chain broke")
    tests = [
        ('When did I mention "bike"?', 4, ["later", "detail", "earlier"]),
        ('What happened to "bike"?', 4, ["earlier", "later"]),
        ('What was the status of "bike" on 2024-03-01?', 3, "broken"),
        ('What was the status of "bike" on 2024-03-01?', 4, "new"),
        ('What was the status of "bike" on 2024-03-03?', 4, "working"),
        ('What was the status of "bike" on 2024-03-03?', 5, None),
        ('When did I get "bike" back?', 2, None),
        ('When did I get "bike" back?', 3, day),
        ('When did I get "bike" back?', 4, None),
        ('How many turns mention "bike"?', 5, 2),
        ('How many days between "bike" and "ride"?', 1, None),
        ('How many days between "bike" and "ride"?', 2, 5),
        ('How many days between "bike" and "ride"?', 3, None),
        ('What caused "bike"?', 2, None),
        ('What caused "bike"?', 3, ["chain broke"]),
    ]
    registry = {"bike": ["one"], "ride": ["two"]}
    with gate("questions") as translate:
        tasks = [plan(translate, t, registry, k) for t, k, _ in tests]
    records = execute(
        work,
        scope="test",
        entities={"one": [1, 0], "two": [0, 1]},
        claims=claims,
        tasks=tasks,
    )
    for task, (_, _, expected), rows in zip(tasks, tests, records["Rows"], strict=True):
        assert answer(task, rows, complete=True) == expected, (task, rows, expected)
        assert answer(task, rows, complete=False) is None
    print(len(tests), "fixture reads passed")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
