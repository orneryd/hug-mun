"""Emit only original source slices. No dictionary is required by the reader."""

import json
import sys
from functools import lru_cache
from pathlib import Path

from build import CONTROLS
from identity_slots_dates import verify
from legend import cost
from measure import save, sha
from packet import bank_for, checks
from pools import alternate
from reader import load
from reading import HEADER, print_page
from source_inventory import arrangement

from lookup import ARMS


@lru_cache(maxsize=65536)
def charge(t):
    return cost(t.replace("\n", "␊").replace("\r", "␍") + "\n")


def pack(bank, old, listings, m, cap):
    mode = "single" if m == "single" else "split"
    ranks = list(map(tuple, listings[mode]))
    if m in ("flat", "Pair"):
        links = [tuple(a) for i in listings[m] for a in listings["links"][i]]
        ranks = alternate(links, ranks)
    whole = {a: bank[a[0]][a[1]][2] for a in ranks}
    existing = {tuple(row[:2]): row for row in old["rows"]}
    held = {k for k, j in existing}
    base = {}
    for a in ranks:
        if a[0] in held and a[0] not in base and a in existing:
            base[a[0]] = a
    for a in existing:
        base.setdefault(a[0], a)
    first = [tuple(a) for a in listings["choice"][m]]
    addresses = list(
        dict.fromkeys(first + list(base.values()) + ranks + list(existing))
    )
    used = cost(HEADER["lines"])
    chars = len(HEADER["lines"])
    rows = []
    for a in addresses:
        k, j = a
        if a in whole:
            t = whole[a]
            start = 0
        else:
            _, _, start, stop = existing[a]
            t = bank[k][j][2][start:stop]
        if chars + len(t) + 1 > 32000 or used + charge(t) > cap:
            continue
        rows.append([k, j, start, start + len(t)])
        chars += len(t) + 1
        used += charge(t)
    while rows:
        ordered = arrangement(rows)
        body, _ = print_page(bank, ordered, "lines", 32000)
        tokens = cost(body)
        if tokens <= cap:
            break
        rows.pop()
    assert rows and tokens <= cap and len(body) <= 32000
    selected = {(k, j) for k, j, a, b in rows}
    assert all(a in selected for a in first)
    return {"mode": "lines", "rows": ordered}, {
        "tokens": tokens,
        "chars": len(body),
        "passages": len(rows),
        "dropped": len(held - {k for k, j in selected}),
    }


def run(s, notes, space, out):
    verify(notes, out, "lists-seal.csv", "literal-evidence")
    verify(notes, space, "headers-seal.csv", "timeline-space")
    verify(notes, space, "seal.csv", "timeline-space")
    budget = load(space / "headers.json")
    graphs, _ = checks(notes)
    files = []
    data = []
    (out / "pack").mkdir()
    for file in sorted((out / "lists").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", file.stem, graphs[file.stem])
        old = load(space / "pack" / file.name)
        packets = {}
        for n, r in load(file).items():
            pages = {m: old[n][m] for m in CONTROLS}
            ceiling = budget.pop(n)[0]
            row = {"name": n, "ceiling": ceiling}
            for m in ARMS:
                page, metrics = pack(bank, pages["prior"], r, m, ceiling)
                row.update({m + "_" + k: v for k, v in metrics.items()})
                pages[m] = page
            packets[n] = pages
            data.append(row)
        path = out / "pack" / file.name
        path.write_text(json.dumps(packets, separators=(",", ":")))
        files.append(path)
        print(file.stem, flush=True)
    assert len(files) == 100 and len(data) == 2000 and not budget
    save(out / "paths.csv", data)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
