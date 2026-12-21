"""Freeze BGE-M3 query projections. Use only the configured private endpoint."""

import hashlib
import json
import os
import sys
from pathlib import Path

import httpx
import numpy as np

# span_read loads the pinned BEAM search path before importing the encoder.
from span_read import inputs
from window_pack import matrix

from topic import parse

# isort: split
from embed_m3 import batches, check, vectorize


def signature(texts):
    return hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode()).hexdigest()


def projections(texts):
    return [[q.original, q.body, q.topic] for q in map(parse, texts)]


def run(s, notes, out):
    if not os.environ.get("BGE_URL"):
        os.environ["BGE_URL"] = os.environ["PAPER_EMBED_URL"]
    groups = {}
    for k, _, blind, _ in inputs(s, notes):
        groups[k] = projections([r["question"] for r in blind])
    strings = list(
        dict.fromkeys(t for rows in groups.values() for row in rows for t in row)
    )
    print(len(groups), len(strings), flush=True)
    with httpx.Client(timeout=120, trust_env=False) as c:
        a = np.vstack([vectorize(c, b) for b in batches(strings)])
    check(a, len(strings))
    by_text = dict(zip(strings, a, strict=True))
    scores = []
    for k, rows in groups.items():
        new = np.asarray([[by_text[t] for t in row] for row in rows])
        with np.load(matrix(s, k)) as f:
            scores.extend((new[:, 0] * f["a"][-20:]).sum(axis=1))
    print("original cosine", np.min(scores), np.mean(scores), flush=True)
    assert len(scores) == 2000 and min(scores) > 0.99
    out.mkdir()
    for k, rows in groups.items():
        with (out / (k + ".npz")).open("xb") as f:
            np.savez(
                f,
                a=np.asarray([[by_text[t] for t in row] for row in rows]),
                digest=signature(rows),
            )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
