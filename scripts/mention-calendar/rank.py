"""Select source addresses without access to question categories or labels."""

import json
import sys
from itertools import zip_longest
from pathlib import Path

import numpy as np
from reply_score import tables
from span_read import inputs
from window_pack import matrix


def bucket_indices(keys, groups):
    lookup = {k: i for i, k in enumerate(keys)}
    return [[lookup[k] for k in bucket] for bucket in groups]


def order(groups, scores, centroid):
    """For each group rank its members. Return whole groups or take one per pass."""
    schedule = np.argsort(-np.asarray(centroid), kind="stable")
    lists = [sorted(groups[j], key=lambda i: -scores[i]) for j in schedule]
    return [i for group in lists for i in group], [
        i for wave in zip_longest(*lists) for i in wave if i is not None
    ]


def group_scores(groups, vectors, queries):
    if not groups:
        return np.empty((len(queries), 0))
    means = np.stack([vectors[g].mean(0) for g in groups])
    return (
        queries
        @ (means / np.maximum(np.linalg.norm(means, axis=1, keepdims=True), 1e-10)).T
    )


def fill(keys, core, dense, other, limit=48):
    """Route duplicates around the requested slots. A missing branch uses dense only."""
    need = min(limit, len(keys) - sum(k.startswith("u") for k in core))
    seen = set(core)
    result = []
    a, b = iter(dense), iter(other)
    for j in range(need):
        it = b if j % 2 else a
        k = next((keys[t] for t in it if keys[t] not in seen), None)
        if k is None:
            k = next(keys[t] for t in a if keys[t] not in seen)
        result.append(k)
        seen.add(k)
    assert len(result) == need
    return result


def run(s, notes, qa, out):
    source = s / "claim-anchors-v1/verified"
    earlier = tables(qa, "native.jsonl")
    back = tables(source, "exchanges.jsonl")
    graphs = {
        g["scope"]: g
        for g in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    with (out / "additions.jsonl").open("x") as dst:
        for scope, docs, blind, sims in inputs(s, notes):
            keys = list(docs)
            graph = graphs.pop(scope)
            assert graph["answers"] == earlier.pop(scope)
            episodes = bucket_indices(keys, graph["episodes"])
            assert [i for g in episodes for i in g] == list(range(len(keys)))
            fixed = [
                list(range(j, min(len(keys), j + 8))) for j in range(0, len(keys), 8)
            ]
            days = bucket_indices(keys, graph["claims"] or [])
            with np.load(matrix(s, scope)) as f:
                a = f["a"]
            centroids = [
                group_scores(g, a[:-20], a[-20:]) for g in (episodes, fixed, days)
            ]
            answers = []
            for i, (hit, q, wide) in enumerate(
                zip(graph["answers"], blind, back.pop(scope), strict=True)
            ):
                vec = sims[i]
                dense = np.argsort(-vec, kind="stable")
                pool, spread = order(episodes, vec, centroids[0][i])
                _, uniform = order(fixed, vec, centroids[1][i])
                _, day = order(days, vec, centroids[2][i])
                arms = {
                    "dense": [],
                    "episode": spread,
                    "pool": pool,
                    "fixed": uniform,
                    "day": day,
                }
                result = {}
                for label, core in [
                    ("guided", hit["guided"]),
                    ("archive", wide["back"]),
                ]:
                    assert len(core) == len(set(core))
                    result[label] = {
                        k: fill(keys, core, dense, extra) for k, extra in arms.items()
                    }
                answers.append(result)
            print(json.dumps({"scope": scope, "answers": answers}), file=dst)
    assert not graphs and not earlier and not back


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
