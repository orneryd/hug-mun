"""Exploratory reading budgets over frozen rankings. No scoring imports."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import HEADER
from repeat import PREFIX, unpack
from source_inventory import arrangement
from span_read import inputs
from timeline_axes import keywords

ARMS = ("keepPool", "keepShare", "pool", "flatPool", "flat", "Pair")


def merge(bank, scores, source, earlier, direct, near, keep, share):
    def text(r):
        k, j, a, b = r
        return bank[k][j][2][a:b]

    originals = {tuple(r[:2]): r for r in source}
    candidates = {}
    support = defaultdict(int)
    for group in (earlier, direct, near):
        for row in group:
            k, j, a, b = row
            if a or b != len(bank[k][j][2]):
                continue
            support[k, j] += 1
            candidates[k, j] = row
    priority = {}
    for addr, row in {**originals, **candidates}.items():
        t = text(row)
        votes = support[addr]
        priority[addr] = (
            votes + scores[addr] + int(any(ch.isdigit() for ch in t)),
            votes,
            -len(t),
        )
    size = 0
    shown = set()
    packet = {}

    def price(r):
        t = text(r)
        return 1 + (5 if t in shown and len(t) > 5 else len(t))

    def add(addr, row):
        nonlocal size
        size += price(row)
        packet[addr] = row
        shown.add(text(row))

    ranked = sorted(originals, key=priority.get, reverse=True)
    seen = set()
    for addr in ranked:
        if addr[0] not in seen or keep:
            add(addr, originals[addr])
            seen.add(addr[0])
    reserve = len(PREFIX)
    # Some source packets use plain lines and fit only without repeat instructions.
    if reserve + size > 32000:
        assert keep
        reserve = len(HEADER["lines"])
        size = sum(len(text(r)) + 1 for r in source)
        assert size + reserve <= 32000
        mode = "lines"
    else:
        mode = "repeat"
    if not keep:
        for addr in ranked:
            if addr not in packet and reserve + size + price(originals[addr]) <= 24000:
                add(addr, originals[addr])
    offers = {
        addr: row
        for addr, row in {**originals, **candidates}.items()
        if addr not in packet
    }
    by_score = sorted(offers, key=priority.get, reverse=True)
    if share:
        turns = defaultdict(int)
        level = {}
        for addr in by_score:
            level[addr] = turns[addr[0]]
            turns[addr[0]] += 1
        by_score.sort(key=level.get)
    for addr in by_score:
        r = offers[addr]
        cost = price(r) if mode == "repeat" else len(text(r)) + 1
        if reserve + size + cost <= 32000:
            packet[addr] = r
            shown.add(text(r))
            size += cost
        if size + reserve >= 31999:
            break
    page = {"mode": mode, "new": [], "rows": arrangement(list(packet.values()))}
    assert {k for k, j in originals} <= {k for k, j in packet}
    assert size + reserve == unpack(bank, page)[0] <= 32000
    return page, {
        "chars": size + reserve,
        "spans": len(packet),
        "reports": len({k for k, j in packet}),
        "removed": sum(packet.get(x) != r for x, r in originals.items()),
    }


def run(s, notes, prior, out):
    verify(notes, prior, "seal.csv", "chain-gaps")
    graphs, _ = checks(notes)
    files = []
    stats = []
    (out / "pack").mkdir()
    for scope, _, qs, _ in inputs(s, notes):
        name = scope + ".json"
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        old = load(prior / "pack" / name)
        data = {}
        for n, item in enumerate(qs):
            key = f"{scope}-{n + 1}"
            q = keywords(item["question"])
            record = old[key]
            scores = {
                (k, j): min(3, len(q & keywords(bank[k][j][2])))
                for arm in ("prior", "direct", "Pair", "flat", "flatDirect")
                for k, j, *_ in record[arm]["rows"]
            }
            page = {m: record[m] for m in ("linked", "source", "prior", "direct")}
            stats_row = {"name": key}
            for mode in ARMS:
                flat = mode.startswith("flat")
                page[mode], stat = merge(
                    bank,
                    scores,
                    record["source"]["rows"],
                    record["prior"]["rows"],
                    record["flatDirect" if flat else "direct"]["rows"],
                    record["flat" if flat else "Pair"]["rows"],
                    mode.startswith("keep"),
                    mode in ("keepShare", "flat", "Pair"),
                )
                stats_row.update({mode + "_" + k: v for k, v in stat.items()})
            stats.append(stats_row)
            data[key] = page
        path = out / "pack" / name
        path.write_text(json.dumps(data, separators=(",", ":")))
        files.append(path)
        print(scope, flush=True)
    assert len(stats) == 2000
    save(out / "paths.csv", stats)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
