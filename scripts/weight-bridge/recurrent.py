"""Independent MLX implementation for the authors' 24-layer HGRNBit checkpoint."""

import json
import sys
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx import nn
from tokenizers import Tokenizer

from decode import ARMS, PROSE, a8, steer, ternary


def scan(x, f):
    # Compose the affine maps (coefficient, input) in parallel.
    n = x.shape[1]
    k = 1
    while k < n:
        x = mx.concatenate([x[:, :k], x[:, k:] + f[:, k:] * x[:, :-k]], axis=1)
        f = mx.concatenate([f[:, :k], f[:, k:] * f[:, :-k]], axis=1)
        k *= 2
    return x


def serial(x, f):
    y = mx.zeros_like(x[:, 0])
    history = []
    for i in range(x.shape[1]):
        y = x[:, i] + f[:, i] * y
        history.append(y)
    return mx.stack(history, axis=1)


class HGRN:
    def __init__(self, folder):
        w = mx.load(str(folder / "model.safetensors"))
        assert sum(v.size for v in w.values()) == 374108160
        self.weights = {
            k: (
                ternary(v) if k.endswith("_proj.weight") or k == "lm_head.weight" else v
            ).astype(mx.float32)
            for k, v in w.items()
        }
        p = mx.softmax(self.weights["model.lower_bounds"], axis=0)
        self.bounds = mx.cumsum(p, axis=0) - p[0]
        self.head = self.weights["lm_head.weight"]
        mx.eval(self.weights, self.bounds)

    def norm(self, x, name):
        return mx.fast.rms_norm(x, self.weights[name + ".weight"], 1e-6)

    def proj(self, x, name):
        return a8(self.norm(x, name + ".norm")) @ self.weights[name + ".weight"].T

    def __call__(self, ids, step=scan, cache=None):
        x = self.weights["model.embeddings.weight"][ids]
        for j in range(24):
            base = f"model.layers.{j}."
            a = base + "attn."
            z = self.norm(x, base + "attn_norm")
            gate = mx.sigmoid(self.proj(z, a + "f_proj"))
            f = self.bounds[j] + (1 - self.bounds[j]) * gate if j else gate
            v = nn.silu(self.proj(z, a + "i_proj")) * (1 - f)
            if cache is not None and j in cache:
                assert ids.shape[1] == 1
                y = f * cache[j] + v
            else:
                y = step(v, f)
            if cache is not None:
                cache[j] = y[:, -1:]
            g = self.norm(self.proj(z, a + "g_proj"), a + "g_norm")
            x = x + self.proj(g * nn.silu(y), a + "o_proj")
            z = self.norm(x, base + "mlp_norm")
            left, right = mx.split(self.proj(z, base + "mlp.gate_proj"), 2, axis=-1)
            x = x + self.proj(nn.silu(left) * right, base + "mlp.down_proj")
        return a8(self.norm(self.norm(x, "model.norm"), "lm_head.norm"))


def check(m, tok):
    losses = []
    for text in PROSE:
        x = mx.array(tok.encode(text).ids)
        z = m(x[None, :-1])[0] @ m.head.T
        losses.extend(
            (mx.logsumexp(z, axis=-1) - z[mx.arange(len(x) - 1), x[1:]]).tolist()
        )
    xs = tok.encode("The day after Monday is").ids
    suffix = []
    for _ in range(12):
        t = (m(mx.array([xs + suffix]))[0, -1] @ m.head.T).argmax().item()
        if t == 2:
            break
        suffix.append(t)
    return {
        "tokens": len(losses),
        "nll": float(np.mean(losses)),
        "sample": tok.decode(suffix),
    }


def run(folder, out):
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    m = HGRN(folder)
    stats = check(m, tok)
    print(stats, flush=True)
    letters = [tok.encode("Answer: " + c).ids for c in "ABCDEX"]
    assert all(x[:-1] == tok.encode("Answer:").ids for x in letters)
    tokens = [x[-1] for x in letters]
    head = np.asarray(m.head[mx.array(tokens)])
    jobs = []
    for r in json.loads((out / "panel.json").read_text()):
        if not r["ids"]:
            continue
        options = "\n".join(f"{k}. {v}" for k, v in zip("ABCDE", r["options"]))
        text = (
            "Pick the single most directly supported option. Reply with its letter only. Reply X if none is supported.\n"
            + r["request"]
            + "\n"
            + options
            + "\nAnswer:"
        )
        jobs.append((tok.encode(text).ids, r))
    jobs.sort(key=lambda x: len(x[0]))
    print(len(jobs), sum(len(x) for x, _ in jobs), len(jobs[-1][0]), flush=True)
    assert len(jobs[-1][0]) <= 2048
    predictions = {}
    for start in range(0, len(jobs), 8):
        batch = jobs[start : start + 8]
        width = len(batch[-1][0])
        padded = mx.array([x + [2] * (width - len(x)) for x, _ in batch])
        h = m(padded)[mx.arange(len(batch)), mx.array([len(x) - 1 for x, _ in batch])]
        free = (h @ m.head.T).argmax(axis=1).tolist()
        for vector, first, (_, r) in zip(np.asarray(h), free, batch, strict=True):
            n = len(r["ids"])
            z = steer(head[[*range(n), -1]], vector, r["scores"])
            ids = r["ids"] + [0]
            predictions[r["key"]] = {
                "picks": {
                    a: ids[j] for a, j in zip(ARMS, z.argmax(axis=1), strict=True)
                },
                "free": first in tokens[:n] + tokens[-1:],
                "logits": z.tolist(),
            }
        if start % 64 == 0:
            print(start, flush=True)
    (out / "hgrn.json").write_text(
        json.dumps({"predictions": predictions, "stats": stats})
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
