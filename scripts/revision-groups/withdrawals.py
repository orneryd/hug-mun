"""Counterexamples indexed by minimal sets of missing observations, up to size two."""

import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from identity_slots_dates import verify
from measure import save
from reader import load
from witness import conflicts, domains, inputs, mask

from check_history import peers
from partitions import group


def minimal(sets):
    return {s for s in sets if not any(t < s for t in sets)}


def invalidated(table, withdrawn, universe):
    if len(withdrawn) > 2 or not withdrawn <= universe:
        raise ValueError("requires fresh history computation")
    return {
        pair
        for pair, conditions in table.items()
        if any(test <= withdrawn for test in conditions)
    }


def run(s, notes, out):
    verify(notes, out, "history-seal.csv", "revision-groups")
    accounts, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in accounts.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    index = {i: r["id"] for i, r in accounts.items()}
    reverse = {v: k for k, v in index.items()}
    low = min(r["received"] for r in accounts.values())
    high = max(r["received"] for r in accounts.values())
    anchors = [x for x in spec["anchors"] if x[-1] <= low]
    bad = conflicts(accounts, roads, out / "vehicles/native", out)
    names = {r["id"] for r in accounts.values() if r["pattern"].strip("?")}
    base = load(out / "recovered.json")["rev" + str(high)]
    pairs = peers(base)
    failures = defaultdict(set)
    mass = Counter()
    for w in worlds(domains(accounts, anchors, roads, high), bad, 2):
        ids = frozenset(index[i] for i, (v, t, miss) in w.items() if miss)
        assert ids <= names
        mass[ids] += 1
        for a, b in pairs:
            if w[reverse[a]][0] != w[reverse[b]][0]:
                assert ids
                failures[a, b].add(ids)
    table = {p: minimal(rules) for p, rules in failures.items()}
    save(
        out / "dependencies.csv",
        [
            {"a": a, "b": b, "required_withdrawals": " ".join(sorted(key))}
            for (a, b), sets in sorted(table.items())
            for key in sorted(sets, key=lambda x: (len(x), sorted(x)))
        ],
    )
    rows = []
    individual = {}
    for size in (1, 2):
        for changes in combinations(sorted(names), size):
            subset = set(changes)
            trial = {i: dict(r) for i, r in accounts.items()}
            for k in subset:
                trial[reverse[k]]["pattern"] = "?" * len(trial[reverse[k]]["pattern"])
            n, result = group(
                worlds(domains(trial, anchors, roads, high), bad, 0), index
            )
            assert n == sum(v for key, v in mass.items() if key <= subset)
            new = peers({r["id"]: r["group"] for r in result})
            assert new <= pairs
            lost = pairs - new
            indexed = invalidated(table, subset, names)
            assert indexed == lost
            if size == 1:
                individual[changes[0]] = lost
            unexpected = lost - set.union(*(individual[k] for k in changes))
            touched = {base[k] for k in subset}
            rows.append(
                {
                    "n": size,
                    "changes": " ".join(changes),
                    "worlds": n,
                    "pairs": len(pairs),
                    "invalid": len(lost),
                    "outside_endpoints": sum(set(p).isdisjoint(subset) for p in lost),
                    "outside_groups": sum(base[a] not in touched for a, b in lost),
                    "joint_only": len(unexpected),
                    "unexplained": len(lost ^ indexed),
                    "examples": " ".join(a + "-" + b for a, b in sorted(unexpected)),
                }
            )
    save(out / "withdrawals.csv", rows)
    for size in (1, 2):
        sample = [r for r in rows if r["n"] == size]
        print(
            size,
            len(sample),
            len(pairs),
            sum(r["invalid"] > 0 for r in sample),
            sum(r["joint_only"] > 0 for r in sample),
            [
                sum(r[k] for r in sample)
                for k in (
                    "invalid",
                    "outside_endpoints",
                    "outside_groups",
                    "joint_only",
                    "unexplained",
                )
            ],
        )
    print("worlds", sum(mass.values()))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
