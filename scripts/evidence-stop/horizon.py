"""Continue after page four, independent of source lists. One address, one page."""

import json
import sys
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader

from stop_read import DEPTH, PAGE

END = 64
STRATEGIES = ("fixed", "wide", "rank")


def fill(candidates, prices, seen, count, cap):
    # First fit in priority order equals repeated ordered scans skipping nonfits.
    rooms = [cap] * count
    pages = [[] for _ in rooms]
    for k in candidates:
        if k in seen or prices[k] > cap:
            continue
        for j, room in enumerate(rooms):
            if room >= prices[k]:
                rooms[j] -= prices[k]
                pages[j].append(k)
                break
    return pages


def run(s, initial, out):
    root = out / "horizon"
    root.mkdir()
    for scope, ts, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        prices = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        name = scope + ".json"
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            orders = z["mention"]
        first = json.loads((initial / "results" / name).read_text())
        payload = []
        for seq, prior in zip(orders, first, strict=True):
            addresses_by_rank = [k for i in seq for k in (r.keys[i], r.replies[i]) if k]
            rank = {
                k: p
                for p, i in enumerate(seq, 1)
                for k in (r.keys[i], r.replies[i])
                if k
            }
            assert len(rank) == len(addresses_by_rank) and set(rank) == set(docs)
            ranked = sorted(addresses_by_rank, key=lambda k: rank[k] * prices[k])
            answers = {}
            for cap in LIMITS:
                seen = set(prior[str(cap)]["full"]["opened"])
                assert all(rank[k] <= cap // 128 for k in seen)
                queues = {
                    "fixed": [k for k in ranked if rank[k] <= cap // 128],
                    "wide": ranked,
                    "rank": addresses_by_rank,
                }
                answers[cap] = {
                    a: fill(c, prices, seen, END - DEPTH, PAGE)
                    for a, c in queues.items()
                }
            payload.append(answers)
        assert len(payload) == 20
        (root / name).write_text(dump(payload))
        print(scope, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
