"""Compare field pooling and source-only attention without access to gold labels."""

import sys
from pathlib import Path

import numpy as np
from activity_fields import LABELS, fields
from clauses import csv_rows
from contradiction_trial import records
from measure import save, sha
from question_audit import proposals
from reader import digest

METHODS = ("pooled", "fields", "attention")


def unit(x):
    return x / (np.linalg.norm(x) or 1.0)


def mix(x):
    active = np.flatnonzero(np.any(x, axis=1))
    y = x.copy()
    if len(active) > 1:
        a = x[active]
        scores = (a @ a.T) * np.sqrt(a.shape[1])
        np.fill_diagonal(scores, -np.inf)
        weights = np.exp(scores - scores.max(axis=1, keepdims=True))
        z = a + (weights / weights.sum(axis=1, keepdims=True)) @ a
        y[active] = np.stack([unit(row) for row in z])
    return y


def rank(q, items):
    if not items or not q.any():
        return [0] * 3
    ids = list(items)
    x, y = map(np.stack, zip(*items.values(), strict=True))
    pooled = np.stack([unit(row.sum(axis=0)) for row in x]) @ unit(q.sum(axis=0))
    count = np.any(q, axis=1).sum()

    def best(values):
        hits = np.flatnonzero(np.abs(values - values.max()) <= 1e-9)
        return ids[hits[0]] if len(hits) == 1 else 0

    return [best(pooled)] + [best((v * q).sum(axis=(1, 2)) / count) for v in (x, y)]


def frames(s, notes, cache):
    spans = fields(s, notes)
    vec = {"": np.zeros(1024)}
    for r in csv_rows(cache / "vectors.csv"):
        path = cache / "vectors" / r["key"]
        assert sha(path) == r["sha"]
        v = np.load(path, allow_pickle=False).astype(np.float64)
        assert v.shape == (1024,) and np.isfinite(v).all() and v.any()
        vec[r["key"]] = unit(v)

    def matrix(row):
        return np.stack([vec[digest(t) if t else ""] for t in row])

    sources = {}
    for (panel, key, side), row in spans.items():
        if panel in ("source", "report"):
            x = matrix(row)
            sources[panel, key] = (x, mix(x))
    queries = {
        (panel, key, k): matrix(row)
        for (panel, key, k), row in spans.items()
        if panel in ("question", "label")
    }
    return sources, queries


def freeze(s, notes, out, base, cache):
    sources, queries = frames(s, notes, cache)
    keys = {
        n: digest(words)
        for n, _, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    rows = []
    for n, _, context, _, bank in records(s, notes, base.joinpath(*(["prior"] * 6))):
        items = {
            j: sources["source", digest(w.words)]
            for j, w in bank.items()
            if sources["source", digest(w.words)][0].any()
        }
        for k in "ab":
            q = queries["question", keys[n], k]
            picked = rank(q, items)
            rows.append(
                dict(
                    name=n,
                    side=k,
                    context=context,
                    pool=len(items),
                    **dict(zip(METHODS, picked, strict=True)),
                )
            )
    assert len(rows) == 400
    save(out / "rank.csv", rows)
    rows = []
    for r in csv_rows(notes / "temporal-agreement/reports.csv"):
        x, y = sources["report", r["id"]]
        # Compare each query prototype to the report as the source.
        labs = [queries["label", label, "a"] for label in LABELS]
        scores = np.array(
            [
                [
                    unit(q.sum(axis=0)) @ unit(x.sum(axis=0)),
                    (q * x).sum(),
                    (q * y).sum(),
                ]
                for q in labs
            ]
        )
        best = [
            int(np.argmax(v) + 1)
            if x[0].any() and (abs(v - v.max()) <= 1e-9).sum() == 1
            else 0
            for v in scores.T
        ]
        for cut in ("arrival", "final"):
            rows.append(
                dict(report=r["id"], cut=cut, **dict(zip(METHODS, best, strict=True)))
            )
    save(out / "motion-rank.csv", rows)
    save(
        out / "vector-seal.csv",
        [{"file": f, "sha256": sha(out / f)} for f in ("rank.csv", "motion-rank.csv")]
        + [{"file": "vectors.csv", "sha256": sha(cache / "vectors.csv")}],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
