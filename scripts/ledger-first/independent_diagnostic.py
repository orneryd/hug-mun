"""Post-scoring diagnostics. Never supply these labels to the reader."""

import sys
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from independent_gate import ledger
from measure import save
from reader import load
from resolve_audit import labels


def slots(ranks, groups, channel, k):
    whole, split, ordered = {}, {}, {}
    for name, (left, right) in groups.items():
        q = set(ranks[name + "Q"][channel][: 2 * k])
        a, b = [set(ranks[name + s][channel][:k]) for s in "AB"]
        whole[name] = int(bool(q & left and q & right))
        split[name] = int(bool((a | b) & left and (a | b) & right))
        ordered[name] = int(bool(a & left and b & right))
    return {
        "channel": channel,
        "slots": 2 * k,
        "n": len(groups),
        "whole": sum(whole.values()),
        "split": sum(split.values()),
        "ordered_split": sum(ordered.values()),
        **interval(whole, split),
    }


def availability(index, groups, rows):
    def contains(predicate):
        turns = {x["turn"] for x in rows if x["day"] and predicate(x)}
        return int(all(turns & group for group in groups))

    a, b = [[x for turn in side for x in index.get(turn, [])] for side in groups]
    dated = int(bool(a and b))
    a, b = [[x for x in side if x["occurred"]] for side in (a, b)]
    occurred = int(bool(a and b))
    a, b = [[x for x in side if x["ordinal"]] for side in (a, b)]
    order = any(
        x["turn"] != y["turn"] and x["ordinal"] < y["ordinal"] for x in a for y in b
    )
    return {
        "overlap": int(bool(groups[0] & groups[1])),
        "calendar": contains(lambda x: True),
        "safe": contains(lambda x: x["safe"]),
        "explicit_year": contains(lambda x: x["precision"] == "full"),
        "dated": dated,
        "occurred": occurred,
        "full": int(bool(a and b)),
        "distinct": int(any(x["turn"] != y["turn"] for x in a for y in b)),
        "ordered": int(order),
    }


def run(f, store, lab, base, notes):
    ranks = load(lab / "ranks.json")
    gold = {n: g for n, _, _, g in labels(base) if g}
    parsed = {n: g for n, g in gold.items() if n + "A" in ranks}
    assert len(gold) == 195 and len(parsed) == 162
    rows = [
        slots(ranks, parsed, c, k)
        for c in ("lex", "dense", "rrf")
        for k in (1, 2, 5, 12)
    ]
    save(notes / "equal-slots.csv", rows)
    audit = []
    for inv in csv_rows(store / "inventory.csv"):
        scope = inv["scope"]
        path = scope + ".json"
        raw = dict(load(f / "inputs" / path))
        cells = load(store / "store" / path)
        index, _ = ledger(scope, raw, cells, True)
        for j in (1, 2):
            name = f"{scope}-{j}"
            if name in gold:
                audit.append(
                    {
                        "name": name,
                        "parsed": int(name in parsed),
                        **availability(index, gold[name], cells),
                    }
                )
    assert len(audit) == len(gold) and {r["name"] for r in audit} == gold.keys()
    save(notes / "cited-dates.csv", audit)
    for subset in (audit, [r for r in audit if r["parsed"]]):
        print(
            len(subset),
            {
                k: sum(r[k] for r in subset)
                for k in audit[0]
                if k not in ("name", "parsed")
            },
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
