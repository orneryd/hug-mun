"""Finite census of inventories. Compare Lean with an independent set-cover calculation."""

import csv
import hashlib
import itertools
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from minimum_evidence import field, item, mention, resolver, subsets

FEATURES = [
    ("color", ("red", "blue")),
    ("frame", ("road", "mountain")),
    ("size", ("small", "large")),
]
OBJECTS = list(itertools.product(range(2), repeat=3))


def key(bits):
    return "B" + "".join(map(str, bits))


def describe(bits, indices):
    return [field(FEATURES[i][0], FEATURES[i][1][bits[i]]) for i in indices]


def shortest(attributes, target, inventory):
    # A fact rules out every alternative differing from the target at that position.
    rivals = set(inventory) - {target}
    excluded = {i: {x for x in rivals if x[i] != target[i]} for i in attributes}
    return next(
        (
            len(combo)
            for combo in subsets(attributes)
            if set().union(*(excluded[i] for i in combo)) == rivals
        ),
        None,
    )


def cases():
    for inventory in subsets(OBJECTS):
        items = [item(key(x), describe(x, range(3))) for x in inventory]
        mask = sum(1 << OBJECTS.index(x) for x in inventory)
        for target in inventory:
            for attrs in subsets(range(3)):
                facts = describe(target, attrs)
                observed = sum(1 << i for i in attrs)
                for mode in ("complete", "open", "keyed"):
                    expected = (
                        shortest(attrs, target, inventory)
                        if mode == "complete"
                        else 1
                        if mode == "keyed"
                        else None
                    )
                    fs = (
                        facts + [field("id", key(target))] if mode == "keyed" else facts
                    )
                    yield (
                        mode,
                        mask,
                        target,
                        len(inventory),
                        observed,
                        expected,
                        mention(items, fs, complete=mode == "complete"),
                    )


def run(work, out):
    count = Counter()
    summary = defaultdict(Counter)
    sizes = defaultdict(Counter)
    raw = work / "matrix.csv"
    with resolver() as gate, raw.open("w") as dst:
        log = csv.writer(dst, lineterminator="\n")
        log.writerow(
            [
                "mode",
                "inventory",
                "target",
                "observations",
                "expected_min",
                "actual_min",
                "result",
            ]
        )
        for group in itertools.batched(cases(), 96):
            results = gate(mentions=[g[-1] for g in group])["mentions"]
            for (mode, mask, target, n, observed, expected, _), r in zip(
                group, results, strict=True
            ):
                actual = r["minimum"]
                log.writerow(
                    [mode, mask, key(target), observed, expected, actual, r["key"]]
                )
                assert r == {
                    "key": key(target) if expected is not None else None,
                    "minimum": expected,
                }, (mask, mode, target, observed, expected, r)
                count[mode] += 1
                summary[mode, observed.bit_count()][actual] += 1
                if observed == 7:
                    sizes[mode, n][actual] += 1
    assert len(count) == 3 and set(count.values()) == {8192}

    def report(table, group):
        for (arm, n), c in sorted(table.items()):
            yield {
                "mode": arm,
                group: n,
                "cases": sum(c.values()),
                "unresolved": c[None],
                **{f"minimum_{j}": c[j] for j in range(4)},
            }

    save(out / "matrix.csv", list(report(summary, "attributes_shown")))
    save(out / "by-size.csv", list(report(sizes, "inventory_size")))
    print(count, hashlib.sha256(raw.read_bytes()).hexdigest())


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
