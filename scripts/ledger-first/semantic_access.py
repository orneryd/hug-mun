"""Use measured access tiers as a scheduling hint, never as a witness."""

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from dual_graph import gate
from measure import save
from promotion import claim, record, request
from resolve_checks import answer
from resolve_questions import execute, plan


def run(work, out):
    raw = subprocess.check_output([str(work / "access")], text=True)
    observed = json.loads(raw)
    assert [x["Count"] for x in observed] == [0, 0, 1, 2, 3, 100]
    assert all(x["Unchanged"] for x in observed)
    day = date(2026, 1, 1).toordinal()

    def report(turn, quote, value):
        pos = f"e{turn}.0"
        return record("access", "bike", pos, turn, quote, "red bike", True), claim(
            pos,
            "status",
            "state",
            value,
            explicit=True,
            subject="bike-1",
            basis="exact",
            day=day,
        )

    a = report(1, "The red bike is fixed.", "fixed")
    b = report(2, "The mechanic fixed the red bike.", "fixed")
    conflict = report(3, "The red bike is broken.", "broken")
    original = request(a, a, 1)
    supported = request(a, b, 2)
    contested = request(a, b, 3, [conflict[1]])

    def decision(sample, evidence, checked):
        return {
            "count": sample["Count"],
            "profile": sample["Profile"],
            "checked": checked,
            "evidence": evidence,
        }

    requests = [decision(x, original, x["Count"] > 3) for x in observed]
    requests.extend([decision(observed[-1], e, False) for e in (supported, contested)])
    requests.append(decision(observed[0], supported, False))
    with gate("tiers") as test:
        results = test(requests)
    assert results == [[x["Count"] == 3, False] for x in observed] + [
        [True, True],
        [True, False],
        [False, True],
    ]
    phases = (
        observed
        + [
            observed[-1] | {"Phase": s}
            for s in ("independent-support", "contradiction")
        ]
        + [observed[0] | {"Phase": "cold-support-control"}]
    )
    rows = []
    for item, (queued, ok) in zip(phases, results, strict=True):
        rows.append(
            {
                "phase": item["Phase"],
                "count": item["Count"],
                "profile": item["Profile"],
                "base": item["Base"],
                "score": item["Score"],
                "unchanged": item["Unchanged"],
                "queue": queued,
                "eligible": ok,
            }
        )
    # Materialize in a second isolated graph after application review.
    # The first six observations concern the same evidence version.
    records = []
    for turn, (_, ok) in enumerate((results[5], results[6], results[7]), 1):
        if ok:
            records.append(
                {
                    "source": "e1.0+e2.0",
                    "kind": "status",
                    "key": "bike-1",
                    "val": "fixed",
                    "day": day,
                    "turn": turn,
                }
            )
        elif records and "until" not in records[-1]:
            records[-1]["until"] = turn
    with gate("questions") as translate:
        tasks = [
            plan(
                translate,
                'What was the status of "red bike" on 2026-01-01?',
                {"red bike": ["bike-1"]},
                known=k,
            )
            for k in (1, 2, 3)
        ]
    response = execute(
        work, scope="access", entities={"bike-1": []}, claims=records, tasks=tasks
    )
    assert [
        answer(t, r, complete=True)
        for t, r in zip(tasks, response["Rows"], strict=True)
    ] == [None, "fixed", None]
    save(out / "access.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
