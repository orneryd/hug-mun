"""Measure the contribution of deeper routes and message size independently."""

import json
import sys
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from pack_source import dump
from read_review import snapshot
from review import plan, required

from routes import SIZES

COST = ("ordinary", "semantic", "deep", "priced", "priced96", "priced_all")
PAIRS = (
    ("semantic", "ordinary"),
    ("deep", "ordinary"),
    ("deep", "semantic"),
    ("priced", "ordinary"),
    ("priced96", "priced"),
    ("priced_all", "priced"),
    ("priced_all", "priced96"),
    ("priced_all", "deep"),
)


def rankings(remaining, rows, fees, path):
    """Yield a full permutation for each policy. Price every member separately."""
    assert len(set(path)) == len(path) and set(path) <= set(remaining)
    for plain, priced, neighbors in [
        ("ordinary", "priced", []),
        ("semantic", "priced96", path[:96]),
        ("deep", "priced_all", path),
    ]:
        vote = {u: 1 / (i + 25) for i, u in enumerate(neighbors)}
        scores = {u: 1 / (i + 25) + vote.get(u, 0.0) for i, u in enumerate(remaining)}
        order = sorted(remaining, key=lambda u: -scores[u])
        extra = [k for u in order for k in rows[u]]
        yield plain, neighbors, extra
        density = {k: scores[u] / fees[k] for u in order for k in rows[u]}
        yield priced, neighbors, sorted(extra, key=lambda k: -density[k])


def run(s, control, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        r, _, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        records = json.loads((control / "pages" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        for packet, seq in zip(records, ranks, strict=True):
            reports = {
                r.keys[j]: [k for k in (r.keys[j], r.replies[j]) if k] for j in seq
            }
            rank = {k: i for i, u in enumerate(reports) for k in reports[u]}
            for prior in packet.values():
                base = set(prior["seen"])
                held = required(base, parents, groups)
                remaining = {
                    u: [k for k in ids if k not in base]
                    for u, ids in reports.items()
                    if not base.issuperset(ids)
                }
                path = prior["runs"]["semantic"]["available"]
                results = {}
                for a, neighbors, extra in rankings(
                    list(remaining), remaining, fees, path
                ):
                    pages = {
                        str(n): plan(
                            ({}, base, held, [], {}),
                            rank,
                            parents,
                            groups,
                            fees,
                            {},
                            "guided",
                            limit=n,
                            promote=extra,
                        )
                        for n in SIZES
                    }
                    if a in ("ordinary", "semantic"):
                        assert pages == prior["runs"][a]["results"]
                    results[a] = {"available": neighbors, "results": pages}
                prior["runs"] = results
        (dest / name).write_text(dump(records))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
