"""Recount loop exits and coverage from stored packets and run the control gate."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import LIMIT, csv_rows
from dual_graph import gate
from intersection_replay import ARMS, prior
from measure import save
from test_intersection import controls


def fixtures(out):
    examples = list(controls())
    with gate("intersection") as apply:
        once = apply([r for _, r, _ in examples])
        many = apply([r | {"rounds": 100, "accesses": 50000} for _, r, _ in examples])
    rows = []
    for (name, _, expected), a, b in zip(examples, once, many, strict=True):
        assert expected == a == b
        rows.append(
            {
                "fixture": name,
                "intersection": int(a[0]),
                "verified": int(a[1]),
                "unchanged_at_100": int(a == b),
            }
        )
    save(out / "fixtures.csv", rows)


def item(r):
    return r["key"], int(r["index"])


def points(r, metric):
    if r["status"] != "valid":
        return 0
    if metric == "ordering":
        return int(r["hit"]) if r["task"] == "event_ordering" else 0
    return int(r["visible"] or 0)


def summarize(out):
    trace = defaultdict(list)
    for row in csv_rows(out / "rounds.csv"):
        trace[item(row)].append(row)
    qs = csv_rows(out / "queries.csv")
    assert len(qs) == len(trace) == 400
    finals = []
    for q in qs:
        path = trace.pop(item(q))
        assert len(path) == int(q["rounds"]) <= 4
        for i, r in enumerate(path, 1):
            assert int(r["round"]) == i
            assert (
                0
                == int(r["verified"])
                <= int(r["matched"])
                <= int(r["activated"])
                <= int(r["common"])
                <= 24
            )
        states = [r["state"] for r in path]
        assert len(set(states[:-1])) == len(states) - 1
        status = (
            "stable"
            if states[-1] == states[-2]
            else "cycle"
            if states[-1] in states[:-1]
            else "limit"
        )
        assert q["stop"] == status and (status != "limit" or len(path) == 4)
        finals.append(path[-1])
    print(
        "stop",
        Counter(q["stop"] for q in qs),
        "independent",
        Counter(q["independent_stop"] for q in qs),
    )
    print("shared feedback differences", sum(q["rerouted"] == "True" for q in qs))
    for field in [
        "common",
        "activated",
        "matched",
        "verified",
        "time_hops",
        "cause_hops",
        "joint_hops",
    ]:
        print(
            field,
            sum(int(r[field]) > 0 for r in finals),
            sum(int(r[field]) for r in finals),
        )
    original = prior()
    stats = json.loads((out / "intervals.json").read_text())
    results = []
    for policy in ("ceiling", "matched"):
        pairs = defaultdict(dict)
        for row in csv_rows(out / (policy + ".csv")):
            scope, i = item(row)
            assert row["arm"] not in pairs[scope, i]
            pairs[scope, i][row["arm"]] = row
            baseline = original[scope][i]
            if row["arm"] == "A":
                assert all(v == baseline[k] for k, v in row.items() if k != "arm")
            assert int(row["chars"]) <= (
                LIMIT if policy == "ceiling" else int(baseline["chars"])
            )
        assert len(pairs) == 400 and all(set(p) == set(ARMS) for p in pairs.values())
        for arm in ARMS:
            results.append(
                {
                    "budget": policy,
                    "arm": arm,
                    "packets": len(pairs),
                    "chars": sum(int(p[arm]["chars"]) for p in pairs.values()),
                    "ordering": sum(points(p[arm], "ordering") for p in pairs.values()),
                    "updates": sum(points(p[arm], "numbers") for p in pairs.values()),
                }
            )
        for k, v in stats[policy].items():
            left, right, split = k.replace("_vs_", "_").split("_")
            subset = [
                p for p in pairs.values() if split == "all" or p[left]["primary"] == "1"
            ]
            assert len(subset) == v["count"]
            assert (
                sum(p[left]["evidence_sha"] != p[right]["evidence_sha"] for p in subset)
                == v["changed"]
            )
            for metric in ["ordering", "numbers"]:
                diff = [
                    points(p[left], metric) - points(p[right], metric) for p in subset
                ]
                m = v[metric]
                assert sum(diff) == m["after"] - m["before"]
                assert m["after"] == sum(points(p[left], metric) for p in subset)
                assert (sum(x > 0 for x in diff), sum(x < 0 for x in diff)) == (
                    m["wins"],
                    m["losses"],
                )
    save(out / "summary.csv", results)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    fixtures(target)
    summarize(target)
