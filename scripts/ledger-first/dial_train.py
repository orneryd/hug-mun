"""Fit two small listwise models on synthetic event histories only."""

import json
import sys
from pathlib import Path

import numpy as np


def softmax(x):
    z = np.exp(x - x.max(axis=-1, keepdims=True))
    return z / z.sum(axis=-1, keepdims=True)


def logits(x, p):
    sim = x[..., :3]
    alpha = softmax(p[12:15] + p[15:18] * sim)
    z = (alpha * sim).sum(axis=-1)
    return x @ p[:6], x @ p[6:12] + p[18] * z, alpha


def histories(seed, n):
    # Four independent hidden keys per event. Near misses share most keys.
    rng = np.random.default_rng(seed)
    ids = rng.integers(0, 9, (n, 9, 4))
    target = rng.integers(0, 9, (n, 1, 4))
    ids = np.where(rng.random(ids.shape) < 0.45, target, ids)
    same = ids == target
    same[..., 0] &= ~same.all(axis=-1)
    pos = rng.integers(0, 9, n)
    same[np.arange(n), pos] = True
    # Simulate the observed cosine channels, never read a real embedding.
    visible = rng.random((n, 9, 3)) > [0.22, 0.14, 0.46]
    cos = np.clip(rng.normal(0.43 + 0.30 * same[:, :, :3], 0.16), -0.5, 1) * visible
    role = (2 * same[:, :, 3].astype(float) - 1) * (rng.random((n, 9)) < 0.42)
    role *= np.where(rng.random(role.shape) < 0.14, -1, 1)
    old = (same.sum(axis=-1) + rng.normal(0, 1.15, role.shape)).argmax(axis=1)
    incumbent = (np.arange(9) == old[:, None]) * (rng.random((n, 1)) > 0.28)
    rrf = incumbent.astype(float) / 61
    for z in [
        cos.mean(axis=-1),
        cos.max(axis=-1),
        cos.mean(axis=-1) + rng.normal(0, 0.13, role.shape),
    ]:
        rank = 1 + (z[:, None, :] > z[:, :, None]).sum(axis=-1)
        rrf += 1 / (60 + rank)
    x = np.concatenate(
        [cos, role[..., None], incumbent[..., None], (rrf * 61 / 4)[..., None]], axis=2
    )
    return x, pos


def gradient(x, y, p):
    linear, learned, alpha = logits(x, p)

    def err(z):
        prob = softmax(z)
        prob[np.arange(len(y)), y] -= 1
        return prob / len(y)

    a, b = err(linear), err(learned)
    sim = x[..., :3]
    z = (alpha * sim).sum(axis=-1)
    h = b[..., None] * p[18] * alpha * (sim - z[..., None])
    return (
        np.concatenate(
            [
                (a[..., None] * x).sum(axis=(0, 1)),
                (b[..., None] * x).sum(axis=(0, 1)),
                h.sum(axis=(0, 1)),
                (h * sim).sum(axis=(0, 1)),
                [(b * z).sum()],
            ]
        )
        + 0.003 * p
    )


def fit():
    x, y = histories(20261219, 1024)
    p = np.zeros(19)
    p[-1] = 1
    for _ in range(250):
        p -= 0.7 * gradient(x, y, p)
    a, b = histories(20261220, 512)
    linear, learned, _ = logits(a, p)
    results = {
        k: int((v.argmax(axis=1) == b).sum())
        for k, v in [("rrf", a[:, :, 5]), ("linear", linear), ("attention", learned)]
    }
    return {
        "train": len(y),
        "held_out": len(b),
        "simulation_full_pool": results,
        "weights": np.round(p, 10).tolist(),
    }


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(fit(), indent=2) + "\n")
