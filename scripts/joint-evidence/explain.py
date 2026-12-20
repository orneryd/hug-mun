"""Find checkable conflicting subsets. Never select a report to overwrite."""

import sys
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from measure import save
from witness import domains, inputs, mask


def minimize(feasible, original, order):
    assert not feasible(original)
    keep = original
    for i in order:
        if not feasible(keep - {i}):
            keep = keep - {i}
    assert not feasible(keep) and all(feasible(keep - {i}) for i in keep)
    return keep


def explain(items, base, roads, cut, i):
    pool = domains(items, base, roads, cut)
    bad = {
        (a, b, t, u)
        for a, b in combinations(pool, 2)
        for _, t, _ in pool[a]
        for _, u, _ in pool[b]
        if abs(t - u) < roads[items[a]["place"], items[b]["place"]]
    }

    @lru_cache(None)
    def ok(keys):
        return next(worlds({k: pool[k] for k in keys}, bad, 0), None) is not None

    all_keys = frozenset(pool)
    assert i in all_keys and ok(all_keys - {i})
    a = minimize(ok, all_keys, sorted(pool))
    b = minimize(ok, all_keys, sorted(pool, reverse=True))
    assert i in a & b
    # Another inclusion-minimal conflict must omit a member of the first one.
    alternatives = [j for j in sorted(a) if not ok(all_keys - {j})]
    if alternatives and a == b:
        other = all_keys - {alternatives[0]}
        b = minimize(ok, other, sorted(other))
    assert bool(alternatives) == (a != b)

    def names(core):
        return " ".join(items[j]["id"] for j in sorted(core))

    return {
        "core": names(a),
        "other": names(b) if a != b else "",
        "size": len(a),
        "multiple": int(a != b),
        "alone": int(not ok(frozenset({i}))),
        "one_peer": int(
            any(not ok(frozenset({i, j})) for j in all_keys - {i})
            and ok(frozenset({i}))
        ),
        "repairable_by_peer": sum(ok(all_keys - {j}) for j in a - {i}),
    }


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    ids = {r["id"]: i for i, r in items.items()}
    base = [
        a
        for a in spec["anchors"]
        if a[-1] <= min(r["received"] for r in items.values())
    ]
    cases = []
    for index, row in enumerate(csv_rows(out / "scenarios.csv"), 1):
        if row["status"] == "FEASIBLE":
            continue
        i = ids[row["report"]]
        r = items[i]
        d = int(row["minutes"])
        changed = items | {
            i: r | {"place": row["place"], "lo": r["lo"] + d, "hi": r["hi"] + d}
        }
        cases.append(
            dict(
                id=f"case{index}",
                stage=row["stage"],
                report=r["id"],
                **explain(changed, base, roads, int(row["cut"]), i),
            )
        )
    save(out / "cores.csv", cases)
    result = []
    for stage in ("receipt", "final"):
        part = [x for x in cases if x["stage"] == stage]
        result.append(
            {
                "stage": stage,
                "rejected": len(part),
                "alone": sum(x["alone"] for x in part),
                "one_peer": sum(x["one_peer"] for x in part),
                "multi_peer": sum(not x["alone"] and not x["one_peer"] for x in part),
                "multiple": sum(x["multiple"] for x in part),
                "max_size": max(x["size"] for x in part),
                "peer_removal_suffices": sum(x["repairable_by_peer"] > 0 for x in part),
            }
        )
    save(out / "explanations.csv", result)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
