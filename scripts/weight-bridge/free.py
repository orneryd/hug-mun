"""Autoregressive decoding over the complete vocabulary, with ephemeral score offsets."""

import json
import sys
from collections import Counter
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx_lm.models.cache import make_prompt_cache
from tokenizers import Tokenizer

from decode import ARMS, chat, convert, read_model
from recurrent import HGRN


def subset(rows):
    counts = Counter()
    for r in rows:
        split = r["key"].split("-")[0]
        if split.startswith("r"):
            yield r
        elif len(r["ids"]) >= 2 and counts[split] < 10:
            yield r
            counts[split] += 1
    assert len(counts) == 4 and sum(counts.values()) == 40


def task(r):
    if r["key"].startswith("r"):
        return (
            r["request"]
            + "\nReply only drift, weave, cross the line or X for no direct observation.",
            r["options"],
        )
    vals = [f"{m:02d}-{d:02d}" for _, _, m, d in r["meta"]]
    msg = r["request"] + "\nWrite only its date as MM-DD or X if uncertain.\n"
    msg += "\n".join(v + " " + s for v, s in zip(vals, r["options"], strict=True))
    return msg, vals


def boosts(scores):
    if not scores:
        return np.zeros((4, 0))
    x = np.asarray(scores).T
    span = np.ptp(x, axis=1, keepdims=True)
    return np.vstack(
        [
            np.zeros(x.shape[1]),
            2 * (x - x.min(axis=1, keepdims=True)) / np.where(span > 0, span, 1),
        ]
    )


def offsets(paths, scores, prefix):
    updates = {}
    n = len(prefix)
    for p, gain in zip(paths, scores, strict=True):
        if p[:n] == prefix and len(p) > n and gain > 0:
            updates[p[n]] = max(updates.get(p[n], 0), gain)
    return updates


def generate(m, tok, rec, r):
    msg, vals = task(r)
    ids = tok.encode(msg + "\nAnswer:" if rec else chat(msg)).ids
    paths = [
        tok.encode("Answer: " + v).ids[len(tok.encode("Answer:").ids) :]
        if rec
        else tok.encode(v).ids
        for v in vals
    ]
    if rec:
        assert all(
            tok.encode("Answer:").ids + p == tok.encode("Answer: " + v).ids
            for p, v in zip(paths, vals, strict=True)
        )
    cache = {} if rec else make_prompt_cache(m)
    tokens = mx.array([ids] * 4)
    seq = [[] for _ in range(4)]
    done = set()
    weights = boosts(r["scores"])
    for _ in range(12):
        if rec:
            logits = m(tokens, cache=cache)[:, -1] @ m.head.T
        else:
            logits = m.model.embed_tokens.as_linear(m.model(tokens, cache=cache)[:, -1])
        # Exact score-space equivalent of the rank-one change validated in decode.py.
        scores = np.array(logits.astype(mx.float32), copy=True)
        for i, ys in enumerate(seq):
            for t, bump in offsets(paths, weights[i], ys).items():
                scores[i, t] += bump
        nxt = scores.argmax(axis=1).tolist()
        for i, t in enumerate(nxt):
            if t == (2 if rec else 151645):
                done.add(i)
            if i not in done:
                seq[i].append(t)
        if len(done) == 4:
            break
        tokens = mx.array(nxt)[:, None]
    return {
        a: tok.decode(y, skip_special_tokens=False).strip()
        for a, y in zip(ARMS[:4], seq, strict=True)
    }


def run(q, out):
    data = list(subset(json.loads((out / "panel.json").read_text())))
    m, tok = read_model(q)
    for mode in ("base", "ternary", "hgrn"):
        if mode == "ternary":
            convert(m)
        if mode == "hgrn":
            m = HGRN(out / "mm")
            tok = Tokenizer.from_file(str(out / "mm/tokenizer.json"))
        pred = {}
        for i, r in enumerate(data):
            pred[r["key"]] = generate(m, tok, mode == "hgrn", r)
            if i % 10 == 0:
                print(mode, i, flush=True)
        (out / ("free-" + mode + ".json")).write_text(json.dumps(pred))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
