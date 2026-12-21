"""Which independently answered follow-ups would identify all outcomes?"""

import sys
from collections import defaultdict
from functools import cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clauses import csv_rows
from measure import save
from witness import conflicts, domains, inputs, mask

from reply_search import adjacent


def partitions(keys, observed, group):
    parts = defaultdict(list)
    for j in group:
        parts[tuple(observed[j][k] for k in keys)].append(j)
    return [tuple(v) for v in parts.values()]


def assess(options, answers):
    indices = tuple(range(len(options)))
    keys = [k for k in options[0] if len(partitions([k], options, indices)) > 1]

    def remaining(group):
        return sum(
            len(set(values)) > 1
            for values in zip(*(answers[j] for j in group), strict=True)
        )

    def worst(ask):
        return max(map(remaining, partitions(ask, options, indices)))

    @cache
    def depth(group):
        if not remaining(group):
            return 0
        plans = []
        for k in keys:
            parts = partitions([k], options, group)
            if len(parts) > 1:
                plans.append(1 + max(map(depth, parts)))
        return min(plans, default=999)

    rows = []
    for n in range(len(keys) + 1):
        choices = [(worst(ask), ask) for ask in combinations(keys, n)]
        loss, ask = min(choices)
        rows.append(
            {
                "contacts": n,
                "unresolved": loss,
                "example": " ".join(ask),
                "plans": sum(r == loss for r, _ in choices),
            }
        )
        if not loss:
            break
    tree = depth(indices)
    return rows, tree if tree < 999 else "impossible"


def run(s, notes, prior, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    messages = [
        {"role": "report", "content": r["text"]}
        for r in csv_rows(notes / "temporal-agreement/reports.csv")
    ]
    assert (
        len(messages) == 20 and sum(len(t["content"]) + 16 for t in messages) <= 16000
    )
    assert not any(adjacent(messages, k) for k in range(1, 21))
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    folder = out / "routes"
    folder.mkdir()
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", folder)
    rows = []
    for cut in sorted(
        {
            max(r["received"] for r in items.values()),
            *(
                a[-1]
                for a in spec["anchors"]
                if a[-1] > max(r["received"] for r in items.values())
            ),
        }
    ):
        pool = domains(items, spec["anchors"], roads, cut)
        hist = list(worlds(pool, bad, 0))
        assert hist and len(pool) == 18
        answers = [
            tuple(w[i][0] for i in pool)
            + tuple(compare(w[i][1], w[j][1]) for i, j in combinations(pool, 2))
            for w in hist
        ]
        for tag, fields in (("both", (0, 1)), ("minute", (1,)), ("identity", (0,))):
            opts = [
                {items[i]["id"]: tuple(w[i][k] for k in fields) for i in pool}
                for w in hist
            ]
            fixed, tree = assess(opts, answers)
            for r in fixed:
                rows.append(
                    dict(
                        cut=cut,
                        histories=len(hist),
                        outcomes=len(set(answers)),
                        asked=tag,
                        adaptive=tree,
                        **r,
                    )
                )
    save(out / "contacts.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
