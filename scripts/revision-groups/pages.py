"""Add whole statements while retaining every byte of the earlier reading."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import lengths, unpack
from source_inventory import arrangement

ARMS = ("open", "flat", "Pair")


def add(bank, rows, offer, flat, initial, limit=32000):
    short, _n, usual = initial
    compress = short < usual
    size = min(short, usual)
    seen = {(k, j) for k, j, a, b in rows}
    shown = {bank[k][j][2][a:b] for k, j, a, b in rows}
    prior = {k for k, j in seen}
    extra = []
    new = 0
    for i in offer["flat" if flat else "joint"]:
        (u, v), (k, j) = offer["pairs"][i]
        assert (u, v) in seen and (k, j) not in seen
        text = bank[k][j][2]
        price = (5 if compress and text in shown and len(text) > 5 else len(text)) + 1
        if size + price <= limit:
            size += price
            extra.append([k, j, 0, len(text)])
            new += int(k not in prior)
            shown.add(text)
            seen.add((k, j))
    assert len(seen) == len(rows) + len(extra)
    page = {
        "mode": "repeat" if compress else "lines",
        "new": [],
        "rows": arrangement(rows + extra),
    }
    assert size <= limit and unpack(bank, page)[0] == size
    return page, {"used": len(extra), "chars": size, "outside": new}


def run(s, notes, prior, out):
    verify(notes, prior / "repeat", "seal.csv", "report-bridge/repeat")
    verify(notes, out, "winners.csv", "revision-groups")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    sizes = []
    files = []
    for item in csv_rows(out / "winners.csv"):
        if not item["file"].endswith(".json"):
            continue
        path = out / item["file"]
        bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
        baseline = load(prior / "repeat/pack" / path.name)
        data = {}
        for key, results in load(path).items():
            original = baseline[key]
            pages = {
                "linked": original["linked"],
                "source": original["source"],
                "outside": original["single"],
            }
            rows = pages["source"]["rows"]
            initial = lengths(bank, rows)
            row = {"name": key}
            for m in ARMS:
                offer = results["open" if m == "open" else "group"]
                pages[m], stats = add(bank, rows, offer, m == "flat", initial)
                row.update({m + "_" + k: v for k, v in stats.items()})
            data[key] = pages
            sizes.append(row)
        p = folder / path.name
        p.write_text(json.dumps(data, separators=(",", ":")))
        files.append(p)
    assert len(files) == 100 and len(sizes) == 2000
    save(out / "paths.csv", sizes)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
