"""Blind local search in the fictional reports. No vehicle key or hidden origin."""

import csv
import json
import re
import sys
from pathlib import Path

from search_chain import incidence, normalize, propagate, ranks, vocabulary

REF = re.compile(r"\br\d+\b")


def lookup(source, rows):
    known = {x["id"] for x in rows}
    explicit = [x for x in REF.findall(source["text"]) if x in known]
    result = {"explicit": explicit, "direct": [], "walk": []}
    if not rows:
        return result

    def clean(r):
        return REF.sub("", r["text"])

    n = len(rows)
    u, _, links = vocabulary(list(map(clean, rows)), [""] * n, [clean(source)])
    # No episode segmentation exists here. Use self links, with receipt adjacency.
    seed = normalize(u)
    self_edges = incidence([[i] for i in range(n)], n)
    near = incidence([[i - 1, i] for i in range(1, n)], n)
    for mode, score in [
        ("direct", seed),
        ("walk", propagate(seed, links, self_edges, near)),
    ]:
        result[mode] = [rows[i]["id"] for i in ranks(score)[0] if score[i, 0] > 0][:3]
    return result


def run(notes, out):
    with (notes / "temporal-agreement/reports.csv").open() as f:
        data = list(csv.DictReader(f))
    views = []
    for r in data:
        for stage, t in [
            ("receipt", int(r["received"])),
            ("final", max(int(x["received"]) for x in data)),
            ("later", 31),
        ]:
            visible = [x for x in data if x != r and int(x["received"]) <= t]
            views.append(
                dict(source=r["id"], stage=stage, known=t, **lookup(r, visible))
            )
    (out / "reports.json").write_text(json.dumps(views))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
