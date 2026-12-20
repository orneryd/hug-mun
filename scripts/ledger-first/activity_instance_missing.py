"""Post-scoring attrition audit only. No data from this module feeds a reader."""

import sys
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from field_retain import mentions
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS
from resolve_audit import labels


def audit(s, prior, lab):
    seen = {
        (r["name"], r["arm"]): int(r["visible"]) for r in csv_rows(lab / "funnel.csv")
    }
    views = {r["scope"]: r for r in csv_rows(prior / "views.csv")}
    rows = []
    current = None
    for n, q, turns, groups in labels(s / "beam-full-2026-12-17"):
        if not groups:
            continue
        scope, num = n.rsplit("-", 1)
        if scope != current:
            file = scope + ".json"
            assert sha(prior / "pool" / file) == views[scope]["pool"]
            _, graph = load(prior / "graph" / file)
            pools = load(prior / "pool" / file)
            windows = load(prior / "view" / file)
            current = scope
        points = reference(q)
        rubric = load(s / "beam-full-2026-12-17/data" / scope / "rubrics.json")[
            "temporal_reasoning"
        ][int(num) - 1]["rubric"][0]
        raw = []
        parsed = []
        for group, point in zip(groups, points, strict=True):
            raw.append(
                {
                    (t, a, b)
                    for t in group
                    for a, b, m, d, y in mentions(turns[t - 1]["content"])
                    if compatible([y, m, d], point)
                }
            )
            parsed.append(
                {
                    ("u" + str(t), i, j)
                    for t in group
                    for i, x in enumerate(graph[str(t)])
                    for j, stamp in enumerate(x[5])
                    if compatible(stamp, point)
                }
            )
        for arm in READERS:
            ix = int(num) - 3
            pool = set(pools[ix][arm])
            visible = windows[ix][arm][2]
            flags = {}
            for col, items in (
                ("raw", raw),
                ("graph", parsed),
                ("pool", [{r for r in side if r[0] in pool} for side in parsed]),
                ("turn", [{r for r in side if r[0] in visible} for side in parsed]),
                (
                    "span",
                    [
                        {r for r in side if r[1] in visible.get(r[0], [])}
                        for side in parsed
                    ],
                ),
            ):
                flags[col] = int(any(a != b for a, b in product(*items)))
            assert (
                flags["graph"]
                >= flags["pool"]
                >= flags["turn"]
                >= flags["span"]
                == seen.pop((n, arm))
            )
            rows.append(
                dict(
                    name=n,
                    arm=arm,
                    reference=int(all(points)),
                    points=sum(bool(v) for v in points),
                    numeric=int(expanded(rubric) is not None),
                    **flags,
                )
            )
    assert len(rows) == 390 and not seen
    save(lab / "missing.csv", rows)
    for arm in READERS:
        print(
            arm,
            {k: sum(r[k] for r in rows if r["arm"] == arm) for k in list(rows[0])[2:]},
        )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
