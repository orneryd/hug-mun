"""Minimal sufficient clock readings across complete feasible timelines."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from measure import save
from witness import conflicts, domains, inputs, mask


def difference_sets(values, answers):
    differences = set()
    for (x, a), (y, b) in combinations(zip(values, answers, strict=True), 2):
        if a != b:
            differences.add(
                frozenset(
                    i for i, (u, v) in enumerate(zip(x, y, strict=True)) if u != v
                )
            )
    return [s for s in differences if not any(t < s for t in differences)]


def minimal(fields, diffs):
    for n in range(len(fields) + 1):
        subsets = [
            x for x in combinations(fields, n) if all(d.intersection(x) for d in diffs)
        ]
        if subsets:
            return subsets
    return []


def run(s, prior, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", out)
    order = sorted(items)
    cut = max(r["received"] for r in items.values())
    h = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
    assert len(h) == 180
    times = [tuple(w[i][1] for i in order) for w in h]
    identities = [tuple(w[i][0] for i in order) for w in h]
    relations = [tuple(compare(a, b) for a, b in combinations(t, 2)) for t in times]
    diffs = difference_sets(times, relations)
    fields = sorted(set().union(*diffs))
    options = minimal(fields, diffs)
    rows = []
    for x in options:
        ids = defaultdict(set)
        results = defaultdict(set)
        for t, y, z in zip(times, identities, relations, strict=True):
            readings = tuple(t[i] for i in x)
            ids[readings].add(y)
            results[readings].add(z)
        assert all(len(z) == 1 for z in results.values())
        rows.append(
            {
                "histories": len(h),
                "clocks": len(set(times)),
                "orderings": len(set(relations)),
                "ask": " ".join(items[order[i]]["id"] for i in x),
                "responses": len(ids),
                "min_id_sets": min(map(len, ids.values())),
                "max_id_sets": max(map(len, ids.values())),
            }
        )
    save(out / "readings.csv", rows)
    save(
        out / "necessary.csv",
        [
            {"one_of": " ".join(items[order[i]]["id"] for i in d)}
            for d in sorted(map(sorted, diffs))
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
