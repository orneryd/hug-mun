"""Check each score from the loaded function plugin against NumPy."""

import numpy as np
from activity_vectors import unit
from dial_train import logits

METHODS = ("prior", "rrf", "linear", "attention", "adapted")
EPS = 1e-9
CYPHER = """UNWIND $candidates AS r
RETURN r.uid, apoc.hugmun.dials(r.sim,r.ranks,r.signals,$frozen),
              apoc.hugmun.dials(r.sim,r.ranks,r.signals,$adapted)"""


def channels(q, x, y):
    count = max(int(q.any(axis=1).sum()), 1)
    aligned = (q * x).sum(axis=1)
    return [
        unit(q.sum(axis=0)) @ unit(x.sum(axis=0)),
        aligned.sum() / count,
        (q * y).sum() / count,
        *aligned,
    ]


def feature_rows(values, role, old, valid):
    rows = []
    for uid, scores in values.items():
        if not valid[uid] and uid != old:
            continue
        ranks = [int(uid == old)]
        for i in range(3):
            ranks.append(
                1
                + sum(
                    valid[k] and float(v[i]) > scores[i] + EPS
                    for k, v in values.items()
                )
                if valid[uid]
                else 0
            )
        rows.append(
            {
                "uid": uid,
                "sim": list(map(float, scores[3:])),
                "ranks": list(map(float, ranks)),
                "signals": [float(role[uid]), float(uid == old)],
            }
        )
    return rows


def reference(row, p):
    rrf = sum(1 / (60 + r) for r in row["ranks"] if r)
    x = np.array([*row["sim"], *row["signals"], rrf * 61 / 4])
    a, b, weights = logits(x, np.array(p))
    return [rrf, a, b, *weights]


def rank(db, values, ref, role, old, valid, models, stats):
    assert set(values) == set(ref)
    for uid, v in values.items():
        assert np.allclose(v, ref[uid], rtol=0, atol=EPS)
        stats["channel_rows"] += 1
    rows = feature_rows(values, role, old, valid)
    check = feature_rows(ref, role, old, valid)
    verify = {r["uid"]: r for r in check}
    if not rows:
        return dict.fromkeys(METHODS, 0)
    scores = {}
    for uid, a, b in db.run(
        CYPHER, {"candidates": rows, "frozen": models[0], "adapted": models[1]}
    ):
        assert uid not in scores
        for observed, p in zip((a, b), models, strict=True):
            expected = reference(verify[uid], p)
            assert np.allclose(observed, expected, rtol=0, atol=EPS)
        stats["rank_rows"] += 1
        scores[uid] = [a[0], a[1], a[2], b[2]]
    assert scores.keys() == verify.keys()
    threshold = sorted((v[0] for v in scores.values()), reverse=True)[
        min(4, len(scores) - 1)
    ]
    shortlist = {k: v for k, v in scores.items() if v[0] >= threshold - EPS}

    def top(i):
        best = max(v[i] for v in shortlist.values())
        winners = [k for k, v in shortlist.items() if v[i] >= best - EPS]
        return winners[0] if len(winners) == 1 else 0

    return dict(zip(METHODS, [old, *map(top, range(4))], strict=True))
