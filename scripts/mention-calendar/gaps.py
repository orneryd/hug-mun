"""Nearest relevant anchors within a session. Read the same frozen chronological projection."""

import json
import sys
from pathlib import Path

import numpy as np
from reply_score import tables
from span_read import inputs

from rank import fill


def anchored(sim, chosen, session):
    """Reserve half the score for the text. No support can cross a session change."""
    own = np.asarray(sim, dtype=float)
    z = (own - own.mean()) / max(own.std(), 1e-9)
    strength = np.where(chosen, np.maximum(0, z), 0)
    left = np.zeros(len(own))
    right = np.zeros(len(own))
    for step in (1, 2, 3):
        weight = (session[step:] == session[:-step]) / step
        left[step:] = np.maximum(left[step:], strength[:-step] * weight)
        right[:-step] = np.maximum(right[:-step], strength[step:] * weight)
    return z + 0.5 * (left + right)


def run(s, notes, out):
    back = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    control = tables(out, "extrapolate.jsonl")
    native = {
        g["scope"]: g
        for g in map(json.loads, (out / "native.jsonl").read_text().splitlines())
    }
    with (out / "gaps.jsonl").open("x") as f:
        for k, docs, _, sims in inputs(s, notes):
            keys = [x for e in native.pop(k)["episodes"] for x in e]
            assert keys == list(docs)
            edges = json.loads(
                (s / "claim-anchors-v1/verified/exchanges" / (k + ".json")).read_text()
            )
            replies = {r["user"]: r["reply"] for r in edges}
            excluded = set(keys) - replies.keys()
            session = np.cumsum([bool(x[1]) for x in docs.values()])
            rows = []
            for sim, prior, old in zip(sims, back.pop(k), control.pop(k), strict=True):
                core = set(prior["back"])
                scores = anchored(sim, np.array([x in core for x in keys]), session)
                budget = len(old["nearby"]) // 2
                order = np.argsort(-scores, kind="stable")
                chosen = fill(keys, core | excluded, order, [], budget)
                additions = [y for x in chosen for y in (x, replies[x])]
                assert len(additions) == 2 * budget
                rows.append({"dense": old["nearby"], "gaps": additions})
            print(json.dumps({"scope": k, "answers": rows}), file=f)
    assert not native and not back and not control


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
