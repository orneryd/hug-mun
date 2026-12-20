"""Find inclusion-minimal sufficient supports, then test withdrawals with the graph."""

import json
import subprocess
import sys
from functools import cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import worlds
from clauses import csv_rows
from measure import save, sha
from supports import conflicts, domains, inputs, mask, options, single


def minimal(universe, enough):
    # If M suffices, any *different* minimal explanation omits a member of M.
    todo = [frozenset(universe)]
    seen = set()
    result = set()
    while todo:
        pool = todo.pop()
        if pool in seen:
            continue
        seen.add(pool)
        if not enough(pool):
            continue
        keep = pool
        for i in sorted(pool):
            if enough(keep - {i}):
                keep = keep - {i}
        assert enough(keep) and all(not enough(keep - {j}) for j in keep)
        result.add(tuple(sorted(keep)))
        todo.extend(pool - {j} for j in sorted(keep))
    return sorted(result, key=lambda k: (len(k), k))


def solve(pool, bad, target):
    original = options(pool, bad, target, set(pool) - {target})
    if len(original) != 1:
        return "", []

    @cache
    def enough(others):
        return options(pool, bad, target, sorted(others)) == original

    return single(original), minimal(set(pool) - {target}, enough)


def run(s, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, out / "native", out)
    anchors = [
        a
        for a in spec["anchors"]
        if a[-1] <= min(r["received"] for r in items.values())
    ]
    pool = domains(items, anchors, roads, max(r["received"] for r in items.values()))
    byname = {r["id"]: i for i, r in items.items()}
    ids = {i: k for k, i in byname.items()}
    groups = {}
    original = {}
    summary = []
    for k, i in byname.items():
        original[k], sets = solve(pool, bad, i)
        groups[k] = [sorted(ids[j] for j in group) for group in sets]
        summary.append(
            {
                "report": k,
                "count": len(sets),
                "helpers": " | ".join(" ".join(p) for p in groups[k]),
            }
        )
    save(out / "alternatives.csv", summary)
    # The explanations are now frozen. No updates to them during withdrawal tests.
    batch = [
        {"Reports": list(byname), "Groups": groups, "Remove": removed}
        for n in range(3)
        for removed in combinations(byname, n)
    ]
    with (out / "alternatives.log").open("w") as log:
        result = subprocess.run(
            [out / "bundle"],
            input=json.dumps(batch),
            text=True,
            stdout=subprocess.PIPE,
            stderr=log,
            check=True,
        )
    records = []
    for query, visible in zip(
        batch,
        (json.loads(x) for x in result.stdout.splitlines() if x.startswith("{")),
        strict=True,
    ):
        lost = query["Remove"]
        assert set(visible) == set(groups) - set(lost)
        # Independent recomputation with all remaining observations.
        remain = {i: domain for i, domain in pool.items() if ids[i] not in lost}
        possible = {k: set() for k in visible}
        for path in worlds(remain, bad, 0):
            for i, (v, _, _) in path.items():
                possible[ids[i]].add(v)
        for k, found in sorted(visible.items()):
            assert possible[k]
            assert found == {
                f"g-{k}-{j}": group
                for j, group in enumerate(groups[k])
                if not set(group) & set(lost)
            }
            chosen = min(found.values(), key=lambda p: (len(p), p)) if found else []
            if found:
                assert (
                    sum(len(texts[byname[x]]["text"]) + 16 for x in [k, *chosen])
                    <= 16000
                )
            records.append(
                {
                    "withdrawn": " ".join(lost),
                    "target": k,
                    "options": len(possible[k]),
                    "fresh": single(possible[k]),
                    "graph": original[k] if found else "",
                    "helpers": len(chosen),
                    "before": original[k],
                }
            )
    assert len(records) == 18 + 306 + 2448
    save(out / "survivors.csv", records)


def score(notes, out, pub):
    assert sha(pub / "survivors.csv") == sha(out / "survivors.csv")
    truth = {
        r["id"]: r["entity"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["origin"] == r["id"]
    }
    rows = csv_rows(out / "survivors.csv")
    previous = {(r["lost"], r["target"]): r for r in csv_rows(pub / "withdrawals.csv")}
    summary = []
    for n in range(3):
        data = [r for r in rows if len(r["withdrawn"].split()) == n]
        if n == 1:
            for r in data:
                old = previous.pop((r["withdrawn"], r["target"]))
                assert old["after"] == r["fresh"] and old["before"] == r["before"]
        summary.append(
            {
                "removed": n,
                "n": len(data),
                "consistent": sum(r["graph"] == r["fresh"] for r in data),
                "correct": sum(r["graph"] == truth[r["target"]] for r in data),
                "wrong": sum(
                    bool(r["graph"]) and r["graph"] != truth[r["target"]] for r in data
                ),
                "held": sum(not r["graph"] for r in data),
                "ambiguous": sum(int(r["options"]) > 1 for r in data),
                "conflicts": sum(int(r["options"]) == 0 for r in data),
                "new_holds": sum(bool(r["before"]) and not r["graph"] for r in data),
            }
        )
    assert not previous
    save(out / "survival.csv", summary)


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
