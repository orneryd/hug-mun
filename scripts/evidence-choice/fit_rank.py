"""Fit on simulated catalog noise, without importing any panel or scorer."""

import hashlib, json, sys
from pathlib import Path
import numpy as np


def archive(seed, n):
    # Six speculative header matches. Records from a neighboring subject often
    # share a broad topic or time. A direct pointer is sparse and more specific.
    g = np.random.default_rng(seed)
    wanted = g.integers(0, 8, (n, 2))
    stored = wanted.copy()
    offset = g.integers(0, 4, n)
    stored[:, 0] = (stored[:, 0] + (offset & 1)) % 8
    stored[:, 1] = (stored[:, 1] + (offset >> 1)) % 8
    hit = (wanted == stored).all(1)
    owner, field = (wanted == stored).T
    probs = np.column_stack(
        [
            np.where(hit, 0.16, 0.004),
            np.where(owner, 0.84, 0.22),
            np.where(field, 0.87, 0.26),
            np.where(hit, 0.70, 0.51),
            np.where(hit, 0.78, 0.30),
            np.where(hit, 0.82, 0.22),
        ]
    )
    flags = (g.random(probs.shape) < probs).astype("f")
    return flags, hit.astype("f")


def fit(root):
    import mlx.core as mx
    import mlx.optimizers as opt
    from mlx import nn

    assert mx.default_device() == mx.gpu
    x, y = archive(8921, 24000)
    X = mx.array(np.column_stack((x, np.ones_like(y))))
    Y = mx.array(y)

    def loss(w):
        return nn.losses.binary_cross_entropy(
            X @ w, Y, with_logits=True, reduction="mean"
        )

    step = mx.value_and_grad(loss)
    optimizer = opt.Adam(learning_rate=0.08)
    w = mx.zeros((7,))
    for _ in range(650):
        v, g = step(w)
        w = optimizer.apply_gradients({"w": g}, {"w": w})["w"]
        mx.eval(w, v, optimizer.state)
    # The intercept and a common positive scale cancel in ranking.
    coef = np.array(w[:-1])
    raw = np.rint(coef * 127 / np.max(np.abs(coef))).astype("i1").tobytes()
    (root / "rank.bin").write_bytes(raw)
    record = dict(
        seed=8921,
        n=len(x),
        hits=int(y.sum()),
        steps=650,
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        loss=v.item(),
    )
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    fit(Path(sys.argv[1]))
