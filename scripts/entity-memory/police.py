"""Earlier-sighting retrieval with query-blind identity tracks on the fictional panel."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from action_windows_tracks import domains, shortest, worlds
from clauses import csv_rows
from measure import save
from possible import NOTES, freeze, grade
from reader import load


def retrospective(pool, bad, query):
    """Remove the query *before* solving. Later observations narrow earlier groups only."""
    left = {i: xs for i, xs in pool.items() if i != query}
    options = {i: set() for i in left}
    for w in worlds(left, bad, 0):
        for i, (vehicle, _, _) in w.items():
            options[i].add(vehicle)
    return options


def snapshots(items, rounds, spec):
    prior = {}
    for stage, cut, claims, _ in rounds:
        if stage != "arrival":
            continue
        for i in claims:
            if items[i]["received"] == cut:
                yield stage, i, prior
        prior = {i: claim[0] for i, claim in claims.items()}

    # Use the same minimum travel test as possible.freeze. No late anchors.
    end = max(r["received"] for r in items.values())
    roads = shortest(spec["minimum_minutes_undirected"])
    pool = domains(items, spec["anchors"], roads, end)
    bad = {
        (i, j, t, u)
        for i, j in combinations(pool, 2)
        for _, t, _ in pool[i]
        for _, u, _ in pool[j]
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    for i in items:
        yield "final", i, retrospective(pool, bad, i)


def rankings(items, views, vectors, states):
    order = sorted(items, key=lambda i: items[i]["received"])
    ranks = []
    for stage, i, options in views:
        assert i not in options
        pos = order.index(i)
        earlier = [j for j in order if items[j]["received"] < items[i]["received"]]
        count = len(earlier)
        keys = [
            next(iter(options[j])) if len(options[j]) == 1 else None for j in earlier
        ]
        raw = vectors[:count]
        for arm, groups in (("raw", None), ("global", ["*"] * count), ("entity", keys)):
            matrix = raw if groups is None or not count else states(raw.copy(), groups)
            assert matrix.shape == raw.shape and np.isfinite(matrix).all()
            scores = matrix @ vectors[pos]
            # Ascending receipt position breaks exact score ties.
            ranked = np.argsort(-scores, kind="stable")
            ranks.append(
                {
                    "stage": stage,
                    "arm": arm,
                    "position": pos + 1,
                    "candidates": count,
                    "grouped": 0
                    if groups is None
                    else sum(g is not None for g in groups),
                    "ranked": " ".join(str(int(p) + 1) for p in ranked),
                }
            )
    return ranks


def evaluate(rows, labels):
    totals = defaultdict(lambda: defaultdict(int))
    for r in rows:
        acc = totals[r["stage"], r["arm"]]
        i = r["position"]
        ranked = list(map(int, r["ranked"].split()))
        assert sorted(ranked) == list(range(1, r["candidates"] + 1))
        relevant = {k for k in ranked if labels[k] == labels[i]}
        acc["queries"] += 1
        acc["prior_pairs"] += len(ranked)
        acc["grouped_pairs"] += r["grouped"]
        acc["no_prior"] += not ranked
        acc["no_same_prior"] += not relevant
        acc["eligible"] += bool(relevant)
        acc["same_prior"] += len(relevant)
        if relevant:
            recovered = len(relevant.intersection(ranked[:3]))
            acc["hit1"] += ranked[0] in relevant
            acc["wrong1"] += ranked[0] not in relevant
            acc["hit3"] += recovered > 0
            acc["complete3"] += recovered == len(relevant)
            acc["same_recovered3"] += recovered
    return [{"stage": stage, "arm": arm, **row} for (stage, arm), row in totals.items()]


def main(s, out):
    from tracks import states

    items, rounds = freeze(s)
    supplied = load(out / "police-vectors.json")
    order = sorted(items, key=lambda i: items[i]["received"])
    assert len(order) == 18 and set(supplied) == {r["id"] for r in items.values()}
    vectors = np.asarray([supplied[items[i]["id"]] for i in order], dtype=np.float32)
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    assert (
        vectors.shape == (18, 1024)
        and np.isfinite(lengths).all()
        and (lengths > 0).all()
    )
    vectors /= lengths
    spec = load(NOTES / "temporal-agreement/map.json")
    ranked = rankings(items, snapshots(items, rounds, spec), vectors, states)
    assert len(ranked) == 108
    save(out / "police-ranks.csv", ranked)

    # Only scoring can read the authored identities and incident times.
    gold = {
        r["id"]: r
        for r in csv_rows(NOTES / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    assert gold.keys() == supplied.keys()
    key = {i: gold[r["id"]] for i, r in items.items()}
    labels = {j: key[i]["entity"] for j, i in enumerate(order, 1)}
    save(out / "police-retrieval.csv", evaluate(ranked, labels))
    totals, orders = grade(items, rounds, key)
    claims = []
    for stage, t in totals.items():
        p = orders[stage]
        assert t["reports"] == 18 and p["pairs"] == 153
        claims.append(
            {
                "stage": stage,
                "reports": t["reports"],
                "identity_correct": t["identity_fixed"] - t["identity_wrong"],
                "identity_wrong": t["identity_wrong"],
                "identity_open": t["identity_open"],
                "identity_conflict": t["conflict"],
                "pairs": p["pairs"],
                "order_correct": p["order_fixed"] - p["order_wrong"],
                "order_wrong": p["order_wrong"],
                "order_open": p["order_open"],
                "order_conflict": p["conflict"],
            }
        )
    save(out / "police-claims.csv", claims)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
