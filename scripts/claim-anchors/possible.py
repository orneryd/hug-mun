"""Common consequences of fictional reports. Keep answers conditional on the model."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import compare, domains, inputs, worlds
from clauses import csv_rows
from measure import save
from reader import load

NOTES = Path(__file__).resolve().parents[2] / "notes/ai-generated"


def observed(items, hist, i):
    """Group by the same minute inside each history, never across alternatives."""
    ids = {w[i][0] for w in hist}
    times = {w[i][1] for w in hist}
    peers = [
        {
            v
            for j, (v, t, _) in w.items()
            if items[j]["place"] == items[i]["place"] and t == w[i][1]
        }
        for w in hist
    ]
    return ids, times, set.intersection(*peers) if peers else set(), set().union(*peers)


def freeze(s):
    items, spec, roads, text = inputs(NOTES, s / "repeated-events-v1/windows")
    filtered = csv_rows(NOTES / "source-traces/filter.csv")
    masked = {k: t for k, _, t in load(s / "source-traces-v1/masked.json")}
    assert {r["source"] for r in filtered if not r["parent"]} == {
        r["id"] for r in items.values()
    }
    for i, r in items.items():
        assert masked[r["id"]] == text[i]["text"]
        r["pattern"] = mask(r["pattern"], text[i]["text"])
    # Pure Python counterpart of action_windows_tracks.conflicts.
    bad = {
        (i, j, t, u)
        for i, j in combinations(items, 2)
        for t in range(items[i]["lo"], items[i]["hi"] + 1)
        for u in range(items[j]["lo"], items[j]["hi"] + 1)
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    cuts = sorted({r["received"] for r in items.values()})
    later = sorted({a[-1] for a in spec["anchors"] if a[-1] > cuts[-1]})
    stages = [("arrival", t) for t in cuts] + [("final", cuts[-1])]
    stages += [(f"later{t}", t) for t in later]
    rounds = []
    for stage, cut in stages:
        pool = domains(items, spec["anchors"], roads, cut)
        hist = list(worlds(pool, bad, 0))
        claims = {i: observed(items, hist, i) for i in pool}
        pairs = {
            (i, j): {compare(w[i][1], w[j][1]) for w in hist}
            for i, j in combinations(pool, 2)
        }
        rounds.append((stage, cut, claims, pairs))
    return items, rounds


def grade(items, rounds, key):
    totals = defaultdict(lambda: defaultdict(int))
    orders = defaultdict(lambda: defaultdict(int))
    for stage, cut, claims, pairs in rounds:
        for i, (ids, times, needed, possible) in claims.items():
            if stage == "arrival" and items[i]["received"] != cut:
                continue
            row = totals[stage]
            row["reports"] += 1
            row["conflict"] += not ids
            if not ids:
                continue
            truth = key[i]
            at = int(truth["truth_minute"])
            actual = {
                key[j]["entity"]
                for j in claims
                if key[j]["place"] == truth["place"]
                and int(key[j]["truth_minute"]) == at
            }
            open_id = len(ids) > 1
            row["identity_fixed"] += not open_id
            row["place_given"] += bool(items[i]["place"])
            row["minute_fixed"] += len(times) == 1
            row["identity_open"] += open_id
            row["open_fixed_minute"] += open_id and len(times) == 1
            row["open_fixed_minute_group"] += (
                open_id and len(times) == 1 and len(needed) >= 2
            )
            row["open_one_possible_group"] += open_id and needed == possible
            row["open_no_named_presence"] += open_id and not needed
            row["identity_wrong"] += not open_id and truth["entity"] not in ids
            row["minute_wrong"] += len(times) == 1 and at not in times
            row["place_wrong"] += truth["place"] != items[i]["place"]
            row["false_presence"] += not needed <= actual
            row["excluded_actual"] += (
                truth["entity"] not in ids or at not in times or not actual <= possible
            )
        for (i, j), signs in pairs.items():
            if stage == "arrival" and max(items[k]["received"] for k in (i, j)) != cut:
                continue
            row = orders[stage]
            actual_order = compare(
                int(key[i]["truth_minute"]), int(key[j]["truth_minute"])
            )
            open_id = any(len(claims[k][0]) > 1 for k in (i, j))
            row["pairs"] += 1
            row["conflict"] += not signs
            row["order_fixed"] += len(signs) == 1
            row["order_wrong"] += len(signs) == 1 and actual_order not in signs
            row["order_open"] += len(signs) > 1
            row["identity_open"] += open_id
            row["fixed_despite_open_identity"] += open_id and len(signs) == 1
    return totals, orders


def run(s, out):
    items, rounds = freeze(s)
    gold = {
        r["id"]: r
        for r in csv_rows(NOTES / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    assert gold.keys() == {r["id"] for r in items.values()}
    totals, orders = grade(items, rounds, {i: gold[r["id"]] for i, r in items.items()})
    assert all(r["reports"] == 18 for r in totals.values())
    assert all(r["pairs"] == 153 for r in orders.values())
    for name, table in (("possible", totals), ("possible-orders", orders)):
        save(out / f"{name}.csv", [{"stage": k, **v} for k, v in table.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
