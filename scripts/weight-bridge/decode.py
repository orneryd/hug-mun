"""Local MLX inference only. No remote code or updates to the checkpoint."""

import json
import sys
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx import nn
from mlx_lm.models.qwen2 import Model, ModelArgs
from tokenizers import Tokenizer

ARMS = ["plain", "rrf", "linear", "index", "reverse"]
PROSE = [
    "The bicycle was repaired on Tuesday. I picked it up from the shop on Wednesday.",
    "Mara planned to leave at noon, but the train did not arrive until three.",
    "The first caller saw a blue car. The second caller could not see its color.",
    "A week after we moved, the plumber fixed the leak under the sink.",
]


def ternary(w):
    x = w.astype(mx.float32)
    s = mx.maximum(mx.mean(mx.abs(x)), 1e-5)
    return (s * mx.clip(mx.round(x / s), -1, 1)).astype(w.dtype)


def a8(x):
    y = x.astype(mx.float32)
    s = mx.maximum(mx.max(mx.abs(y), axis=-1, keepdims=True), 1e-5) / 127
    return (s * mx.clip(mx.round(y / s), -128, 127)).astype(x.dtype)


class Converted(nn.Module):
    def __init__(self, layer):
        super().__init__()
        layer.weight = ternary(layer.weight)
        mx.eval(layer.weight)
        self.projection = layer

    def __call__(self, x):
        return self.projection(a8(x))


def convert(model):
    count = 0
    for layer in model.layers:
        for block, names in [(layer.self_attn, "q k v o"), (layer.mlp, "up gate down")]:
            for name in names.split():
                k = name + "_proj"
                v = getattr(block, k)
                count += v.weight.size
                setattr(block, k, Converted(v))
    return count


def read_model(folder):
    args = ModelArgs.from_dict(json.loads((folder / "config.json").read_text()))
    model = Model(args)
    weights = mx.load(str(folder / "model.safetensors"))
    model.load_weights(list(weights.items()), strict=True)
    model.eval()
    assert len(model.layers) == 28 and args.tie_word_embeddings
    assert model.model.embed_tokens.weight.dtype == mx.bfloat16
    return model, Tokenizer.from_file(str(folder / "tokenizer.json"))


def steer(head, h, scores):
    # Each arm gets its own temporary candidate rows. The refusal row stays fixed.
    y = np.asarray(scores, dtype=np.float32).T
    span = np.ptp(y, axis=1, keepdims=True)
    d = 2 * (y - y.min(axis=1, keepdims=True)) / np.where(span > 0, span, 1)
    d = np.vstack([np.zeros_like(d[0]), d, d[-1, ::-1]])
    d = np.pad(d, ((0, 0), (0, 1)))
    denom = h @ h
    assert np.isfinite(denom) and denom > 0
    adapted = head[None, :, :] + d[:, :, None] * (h / denom)
    logits = adapted @ h
    np.testing.assert_allclose(logits, (head @ h)[None, :] + d, atol=0.0001, rtol=0)
    return logits


def chat(msg):
    return (
        "<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\n"
        + msg
        + "<|im_end|>\n<|im_start|>assistant\n"
    )


def prompt(r):
    return chat(
        "Pick the single most directly supported option. Reply with its letter only. Reply X if none is supported.\n"
        + r["request"]
        + "\n"
        + "\n".join(f"{k}. {v}" for k, v in zip("ABCDE", r["options"]))
    )


def sanity(model, tok):
    losses = []
    for msg in PROSE:
        x = mx.array(tok.encode(msg).ids)
        z = model(x[None, :-1])[0].astype(mx.float32)
        losses.extend(
            (mx.logsumexp(z, axis=-1) - z[mx.arange(len(x) - 1), x[1:]]).tolist()
        )
    xs = tok.encode(
        chat("Complete this sentence with one word. The day after Monday is")
    ).ids
    suffix = []
    for _ in range(12):
        t = model(mx.array([xs + suffix]))[0, -1].argmax().item()
        if t == 151645:
            break
        suffix.append(t)
    return {
        "tokens": len(losses),
        "nll": float(np.mean(losses)),
        "sample": tok.decode(suffix),
    }


def run(folder, out):
    model, tok = read_model(folder)
    letters = [tok.encode(c).ids for c in "ABCDEX"]
    assert all(len(x) == 1 for x in letters)
    tokens = [x[0] for x in letters]
    head = np.asarray(
        model.model.embed_tokens.weight[mx.array(tokens)].astype(mx.float32)
    )
    rows = json.loads((out / "panel.json").read_text())
    jobs = sorted(
        [(tok.encode(prompt(r)).ids, r) for r in rows if r["ids"]],
        key=lambda x: len(x[0]),
    )
    print("jobs", len(jobs), sum(len(x) for x, _ in jobs), len(jobs[-1][0]), flush=True)
    for mode in ["base", "ternary"]:
        count = convert(model) if mode == "ternary" else 0
        stats = sanity(model, tok)
        print(mode, count, stats, flush=True)
        predictions = {}
        for start in range(0, len(jobs), 6):
            batch = jobs[start : start + 6]
            width = len(batch[-1][0])
            padded = mx.array([x + [151643] * (width - len(x)) for x, _ in batch])
            h = model.model(padded)[
                mx.arange(len(batch)), mx.array([len(x) - 1 for x, _ in batch])
            ]
            free = model.model.embed_tokens.as_linear(h).argmax(axis=1).tolist()
            for vector, first, (_, r) in zip(
                np.asarray(h.astype(mx.float32)), free, batch, strict=True
            ):
                m = len(r["ids"])
                z = steer(head[[*range(m), -1]], vector, r["scores"])
                ids = r["ids"] + [0]
                predictions[r["key"]] = {
                    "picks": {
                        a: ids[j] for a, j in zip(ARMS, z.argmax(axis=1), strict=True)
                    },
                    "free": first in tokens[:m] + tokens[-1:],
                    "logits": z.tolist(),
                }
            if start % 60 == 0:
                print(start, flush=True)
        (out / (mode + ".json")).write_text(
            json.dumps({"predictions": predictions, "stats": stats})
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
