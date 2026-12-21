"""Acquire both halves of an exchange without filling the remaining archive."""

import json
import sys
from pathlib import Path

import numpy as np
from reply_score import tables
from span_read import inputs
from window_pack import matrix

from rank import bucket_indices, fill, group_scores, order


def nearby(hits, n):
    seen = set()
    for i in hits:
        for off in (0, -1, 1, -2, 2, -3, 3):
            j = int(i) + off
            if 0 <= j < n and j not in seen:
                seen.add(j)
                yield j


def run(s, notes, out):
    prev = s / "claim-anchors-v1/verified"
    old = tables(prev, "exchanges.jsonl")
    live = {
        g["scope"]: g
        for g in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    with (out / "extrapolate.jsonl").open("x") as f:
        for k, docs, _, sims in inputs(s, notes):
            graph = live.pop(k)
            keys = list(docs)
            edges = json.loads((prev / "exchanges" / (k + ".json")).read_text())
            pair = {r["user"]: r["reply"] for r in edges}
            assert len(pair) == len(set(pair.values())) == len(
                edges
            ) and pair.keys() <= set(keys)
            unpaired = set(keys) - pair.keys()
            groups = bucket_indices(keys, graph["episodes"])
            fixed = [
                list(range(i, min(i + 8, len(keys)))) for i in range(0, len(keys), 8)
            ]
            with np.load(matrix(s, k)) as data:
                a = data["a"]
            centroids = [group_scores(g, a[:-20], a[-20:]) for g in [groups, fixed]]
            answers = []
            for i, (vec, prior) in enumerate(zip(sims, old.pop(k), strict=True)):
                core = set(prior["back"])
                assert all((u in core) == (r in core) for u, r in pair.items())
                n = min(256, len(pair.keys() - core) // 2)
                dense = np.argsort(-vec, kind="stable")
                episodes, _ = order(groups, vec, centroids[0][i])
                fixed_pool, _ = order(fixed, vec, centroids[1][i])
                options = {}
                for arm, other in [
                    ("dense", ()),
                    ("episodes", episodes),
                    ("fixed", fixed_pool),
                    ("nearby", nearby(dense, len(keys))),
                ]:
                    selected = fill(keys, core | unpaired, dense, other, n)
                    options[arm] = [z for x in selected for z in (x, pair[x])]
                answers.append(options)
            print(json.dumps({"scope": k, "answers": answers}), file=f)
    assert not live and not old


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
