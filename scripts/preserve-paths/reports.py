"""Small reading budget over existing fictional observations. No new facts."""

import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from witness import conflicts, domains, inputs, mask

LIMIT = 640
HEADER = "Place, earliest, latest, tag. ? means unknown. Minutes from origin.\n"


def projection(r):
    return f"{r['place']} {r['lo']} {r['hi']} {r['pattern']}"


def decode(line):
    place, start, end, tag = line.split()
    return {"place": place, "lo": int(start), "hi": int(end), "pattern": tag}


def sufficient(ranking, solve):
    retained = list(ranking)
    expected = solve(frozenset(retained))
    for key in reversed(ranking[2:]):
        left = frozenset(retained) - {key}
        if solve(left) == expected:
            retained.remove(key)
    return retained


def parallel(rank, solve):
    keys = frozenset(rank)
    before = solve(keys)
    return rank[:2] + [i for i in rank[2:] if solve(keys - {i}) != before]


def fit(order, sizes, maximum):
    chosen = []
    size = 0
    for key in order:
        if size + sizes[key] <= maximum:
            size += sizes[key]
            chosen.append(key)
    return chosen, size


def evaluator(pool, bad, target):
    @lru_cache(None)
    def solve(keys):
        assert target in keys
        subset = {k: v for k, v in pool.items() if k in keys}
        result = frozenset(w[target][0] for w in worlds(subset, bad, 0))
        if not result:
            raise ValueError("inconsistent time or identity inputs")
        return result

    return solve


def prepare(s, notes, out):
    vehicle = out / "reports/vehiclesRun"
    verify(notes, vehicle, "history-seal.csv", "revision-groups")
    verify(notes, out / "reports", "identity-seal.csv", "clarify")
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    lookup = {r["id"]: i for i, r in items.items()}
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    compact = {
        i: {**decode(projection(r)), "received": r["received"]}
        for i, r in items.items()
    }
    assert all(all(r[k] == items[i][k] for k in r) for i, r in compact.items())
    bad = conflicts(items, roads, vehicle / "vehicles/native", out)
    ranks = {
        (r["stage"], r["method"], r["subject"]): r["raw"].split()
        for r in csv_rows(vehicle / "selection.csv")
    }
    sizes = {
        "raw": {i: 16 + len(texts[i]["text"]) for i in items},
        "fields": {i: 16 + len(projection(items[i])) for i in items},
    }
    assert sum(sizes["raw"].values()) <= 16000
    rows = []
    audits = []
    for old in csv_rows(out / "reports/identities.csv"):
        stage = old["stage"]
        cut = int(old["cut"])
        name = old["subject"]
        target = lookup[name]
        pool = domains(items, spec["anchors"], roads, cut)
        assert domains(compact, spec["anchors"], roads, cut) == pool
        solve = evaluator(pool, bad, target)
        full = solve(frozenset(pool))
        assert full == set(old["possible"].split())
        for arm in ("Pair", "flat", "single"):
            rank = [target] + [
                lookup[k]
                for k in ranks["arrival" if stage == "arrival" else "final", arm, name]
            ]
            assert set(rank) <= set(pool) and len(set(rank)) == len(rank)
            minimal = sufficient(rank, solve)
            reachable = solve(frozenset(rank))
            assert full <= reachable
            naive = parallel(rank, solve)
            after = solve(frozenset(naive))
            assert reachable == solve(frozenset(minimal)) and reachable <= after
            audits.append(
                {
                    "stage": stage,
                    "subject": name,
                    "search": arm,
                    "full": len(reachable),
                    "sequential": len(minimal),
                    "parallel": len(naive),
                    "after": len(after),
                    "lost": int(len(reachable) == 1 and len(after) > 1),
                    "extra": " ".join(
                        items[i]["id"] for i in minimal if i not in naive
                    ),
                }
            )
            for method in ("rank", "reserve"):
                order = (
                    rank
                    if method == "rank"
                    else minimal + [k for k in rank if k not in minimal]
                )
                for kind, costs in sizes.items():
                    header = 0 if kind == "raw" else len(HEADER)
                    chosen, cost = fit(order, costs, LIMIT - header)
                    assert chosen[:2] == rank[:2] and cost + header <= LIMIT
                    candidates = solve(frozenset(chosen))
                    assert reachable <= candidates
                    if set(minimal) <= set(chosen):
                        assert candidates == reachable
                    rows.append(
                        {
                            "stage": stage,
                            "cut": cut,
                            "subject": name,
                            "search": arm,
                            "method": method,
                            "format": kind,
                            "count": len(chosen),
                            "chars": cost + header,
                            "missing_partner": int(len(rank) == 1),
                            "complete": int(set(minimal) <= set(chosen)),
                            "needed": len(minimal),
                            "candidates": " ".join(sorted(candidates)),
                            "chosen": " ".join(items[i]["id"] for i in chosen),
                        }
                    )
    assert len(rows) == 18 * 5 * 3 * 2 * 2
    save(out / "choices.csv", rows)
    save(out / "deletion.csv", audits)
    save(
        out / "choices-seal.csv",
        [{"file": "choices.csv", "sha256": sha(out / "choices.csv")}],
    )


def grade(notes, out):
    verify(notes, out, "choices-seal.csv", "preserve-paths")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    results = {}
    for r in csv_rows(out / "choices.csv"):
        key = tuple(r[k] for k in ("stage", "search", "method", "format"))
        counts = results.setdefault(key, Counter())
        options = r["candidates"].split()
        counts["n"] += 1
        if not options:
            counts["conflict"] += 1
        elif len(options) > 1:
            counts["ambiguous"] += 1
        else:
            counts["correct" if truth[r["subject"]] in options else "wrong"] += 1
        counts["in_set"] += truth[r["subject"]] in options
        counts["max_chars"] = max(counts["max_chars"], int(r["chars"]))
        for k in ("complete", "missing_partner", "count"):
            counts[k] += int(r[k])
    fields = (
        "n",
        "correct",
        "wrong",
        "ambiguous",
        "conflict",
        "in_set",
        "complete",
        "max_chars",
        "missing_partner",
        "count",
    )
    assert len(results) == 60 and all(r["n"] == 18 for r in results.values())
    save(
        out / "stress.csv",
        [
            {
                "stage": a,
                "search": b,
                "method": c,
                "format": d,
                **{k: r[k] for k in fields},
            }
            for (a, b, c, d), r in results.items()
        ],
    )


if __name__ == "__main__":
    {"prepare": prepare, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
