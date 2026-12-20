"""Fit a gate only on masked source copies. No references or question input to adapt."""

import json
import sys
from pathlib import Path

import numpy as np
from activity_vectors import frames
from clauses import csv_rows
from dial_train import gradient
from measure import sha


def adapt(sources, weights):
    rng = np.random.default_rng(20261221)
    bank = [x for _, x in sorted(sources.items()) if x.any()]
    pairs = []
    for i, row in enumerate(bank):
        fields = np.flatnonzero(row.any(axis=1))
        if len(fields) < 2:
            continue
        q = row.copy()
        q[rng.choice(fields)] = 0
        # Sample without replacement, omitting the seed window.
        ids = rng.choice(len(bank) - 1, size=8, replace=False)
        examples = [row] + [bank[j + int(j >= i)] for j in ids]
        pairs.append((np.stack(examples) * q).sum(axis=-1))
    x = np.zeros((len(pairs), 9, 6))
    x[:, :, :3] = pairs
    y = np.zeros(len(x), dtype=int)
    p = np.array(weights, dtype=float)
    for _ in range(100):
        p[12:] -= 0.4 * gradient(x, y, p)[12:]
    return {
        "windows": len(sources),
        "active": len(bank),
        "masked": len(x),
        "weights": p.round(10).tolist(),
    }


def fit(s, notes, cache, out):
    root = notes / "temporal-attention-dials/results"
    assert sha(out / "weights.json") == next(
        r["sha256"]
        for r in csv_rows(root / "sealed.csv")
        if r["file"] == "weights.json"
    )
    source, _ = frames(s, notes, cache)
    inputs = {k: x for (kind, k), (x, _) in source.items() if kind == "source"}
    model = adapt(inputs, json.loads((out / "weights.json").read_text())["weights"])
    (out / "adapted.json").write_text(json.dumps(model, indent=2) + "\n")


if __name__ == "__main__":
    fit(*map(Path, sys.argv[1:]))
