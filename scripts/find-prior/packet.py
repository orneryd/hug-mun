"""Pay for a missing source using only redundant spans. No references."""

import json
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from clauses import csv_rows
from discover import keywords, save, sha
from operation_router_dense import short
from prewrite import encode
from reader import load
from source_inventory import arrangement

ARMS = ("seed", "Flat", "Joint", "Destination", "Recent")


def bank_for(base, scope, expected):
    path = base / "graph" / (scope + ".json")
    assert sha(path) == expected
    return {"u" + k: v for k, v in load(path)[1].items()}


def ranks(r, m):
    return r[m] or r["Flat"]


@lru_cache(maxsize=2048)
def expense(n):
    return sum(len(short(i)) + 2 for i in range(n))


def update(rows, bank, q, keys):
    counts = Counter(k for k, *_ in rows)
    missing = [k for k in keys if not counts[k] and bank[k]]
    if not missing:
        return [], []
    want = keywords(q)

    def weight(row):
        k, j, a, b = row
        return len(keywords(bank[k][j][2][a:b]) & want)

    order = sorted(
        (i for i, row in enumerate(rows) if counts[row[0]] > 1),
        key=lambda i: (weight(rows[i]), rows[i][2] - rows[i][3], i),
    )
    left = 32000 - sum(b - a for _, _, a, b in rows)
    added = []
    gone = []
    for k in missing:
        possibilities = [
            [k, j, 0, len(row[2])] for j, row in enumerate(bank[k]) if row[2]
        ]
        if not possibilities:
            continue
        best = max(possibilities, key=lambda r: (weight(r), -r[3]))
        if not weight(best):
            continue
        room = left
        remove = []
        available = counts.copy()
        for i in order:
            if room >= best[3] + expense(
                len(rows) + len(added) + 1 - len(gone) - len(remove)
            ):
                break
            key, _, a, b = rows[i]
            if i in gone or available[key] <= 1:
                continue
            remove.append(i)
            available[key] -= 1
            room += b - a
        if room >= best[3] + expense(
            len(rows) + len(added) + 1 - len(gone) - len(remove)
        ):
            added.append(best)
            gone.extend(remove)
            counts = available
            left = room - best[3]
    return gone, added


def apply(rows, change):
    gone, added = change
    removed = set(gone)
    result = arrangement([r for i, r in enumerate(rows) if i not in removed] + added)
    assert {r[0] for r in rows} <= {r[0] for r in result}
    return result


def checks(notes):
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    packets = {
        r["file"]: r["sha256"] for r in csv_rows(notes / "temporal-intact/seal.csv")
    }
    return graphs, packets


def prior(s, scope, packets):
    file = "pack/" + scope + ".json"
    path = s / "intact-v1" / file
    assert sha(path) == packets[file]
    return load(path)


def run(s, notes, out, width=2):
    graphs, packets = checks(notes)
    results = []
    folder = out / "changes"
    folder.mkdir()
    for lock in csv_rows(out / "seal.csv"):
        scope = lock["scope"]
        path = out / "rank" / (scope + ".json")
        assert sha(path) == lock["sha256"]
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        original = prior(s, scope, packets)
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        cases = {}
        for i, (r, q) in enumerate(zip(load(path), blind, strict=True), 1):
            name = f"{scope}-{i}"
            assert r["seed"] == q["ranks"]
            rows = original[name]["both_pages"]
            encode(bank, rows)
            cache = {}
            cases[name] = {}
            for m in ARMS:
                pair = tuple(ranks(r, m)[:width])
                if pair not in cache:
                    cache[pair] = update(rows, bank, q["question"], pair)
                    encode(bank, apply(rows, cache[pair]))
                cases[name][m] = cache[pair]
        dest = folder / path.name
        dest.write_text(json.dumps(cases, separators=(",", ":")))
        results.append({"scope": scope, "sha256": sha(dest)})
        print(scope, flush=True)
    assert len(results) == 100
    save(out / "changes.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), width=24 if sys.argv[4:] == ["wide"] else 2)
