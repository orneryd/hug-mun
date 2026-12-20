"""Constrained replacement under the fixed reading limit, without scoring inputs."""

import json
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import CAUTION, cost, print_page
from source_inventory import arrangement
from timeline_axes import keywords

ARMS = ("single", "flat", "spare", "exchange", "Pair")


def allocate(bank, obs, rows, q, item, method, limit=32000):
    proposals = item["pairs"]
    order = item["flat" if method == "flat" else "joint"]
    protected = {tuple(a) for a, _ in proposals}
    keep = {(k, j): [k, j, a, b] for k, j, a, b in rows}
    assert len(keep) == len(rows) and protected <= keep.keys()
    size = cost("lines", len(rows)) + sum(b - a for k, j, a, b in rows)
    counts = Counter(k for k, j in keep)
    full = Counter(k for k, j, a, b in rows if b - a == len(bank[k][j][2]))
    initial = set(counts)
    budget = 0 if method == "spare" else 4096
    broad = method == "exchange"
    possible = []
    if order and budget:
        want = keywords(q)
        for k, j, a, b in rows:
            if (
                (k, j) in protected
                or obs[k][j]
                or bank[k][j][4]
                or (counts[k] == 1 and not broad)
            ):
                continue
            text = bank[k][j][2][a:b]
            if CAUTION.search(text) or keywords(text) & want:
                continue
            possible.append((b - a == len(bank[k][j][2]), -(1 + b - a), k, j))
    possible.sort()
    used = removed = freed = 0
    for i in order:
        (u, v), (k, j) = proposals[i]
        assert (u, v) in keep and k not in counts
        text = bank[k][j][2]
        need = size + len(text) + 1 - limit
        # Collect a transaction locally. No eviction is committed on a failed fit.
        credit = 0
        drop = []
        pending = Counter()
        intact = Counter()
        if need > budget - freed:
            continue
        for whole, neg, x, y in possible:
            if credit >= need:
                break
            if (x, y) not in keep or freed + credit - neg > budget:
                continue
            if not broad and (
                counts[x] - pending[x] <= 1 or (whole and full[x] - intact[x] <= 1)
            ):
                continue
            pending[x] += 1
            intact[x] += int(whole)
            drop.append((x, y))
            credit -= neg
        if credit < need:
            continue
        for key in drop:
            del keep[key]
        counts.subtract(pending)
        full.subtract(intact)
        keep[k, j] = [k, j, 0, len(text)]
        counts[k] = full[k] = 1
        size += len(text) + 1 - credit
        freed += credit
        removed += len(drop)
        used += 1
    out = arrangement(list(keep.values()))
    if not broad:
        assert initial <= {k for k, j in keep}
    assert freed <= budget and protected <= keep.keys()
    assert len(print_page(bank, out, "lines", limit)[0]) == size
    return {"mode": "lines", "rows": out}, {
        "used": used,
        "chars": size,
        "removed": removed,
        "freed": freed,
        "lost": len(initial - {k for k, j in keep}),
    }


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "action-index")
    verify(notes, out, "winners.csv", "report-bridge")
    verify(notes, out, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    costs = []
    files = []
    for row in csv_rows(out / "winners.csv"):
        if not row["file"].endswith(".json"):
            continue
        path = out / row["file"]
        bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
        obs = load(out / "observations" / path.name)
        base = load(prior / "pack" / path.name)
        qs = load(s / "beam-m3-2026-12-17/data" / path.stem / "blind.json")
        data = {}
        for key, rec in load(path).items():
            q = qs[int(key.rsplit("-", 1)[1]) - 1]["question"]
            pages = {"linked": base[key]["linked"], "source": base[key]["append"]}
            stats = {"name": key}
            for method in ARMS:
                item = rec["single" if method == "single" else "multi"]
                pages[method], metrics = allocate(
                    bank, obs, pages["source"]["rows"], q, item, method
                )
                stats.update({method + "_" + k: v for k, v in metrics.items()})
            costs.append(stats)
            data[key] = pages
        p = folder / path.name
        p.write_text(json.dumps(data, separators=(",", ":")))
        files.append(p)
        print(path.stem, flush=True)
    assert len(files) == 100 and len(costs) == 2000
    save(out / "paths.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
