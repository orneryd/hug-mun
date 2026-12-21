"""Exploratory stress split and decision-preserving packing."""

import numpy as np
import json, sys, itertools, hashlib
from pathlib import Path
from learn import samples
from policy import unpack, FIELDS, observe
from panel import panel


def compact(w):
    # Subtract the minimum in each row. Encode one 3-bit width per row, then four unsigned offsets.
    bits = ""
    for row in w:
        shifted = row - row.min()
        width = int(shifted.max()).bit_length()
        if not 1 <= width <= 8:
            raise ValueError("range")
        bits += format(width - 1, "03b") + "".join(
            format(v, f"0{width}b") for v in shifted
        )
    bits += "0" * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


def expand(raw):
    bits = "".join(format(x, "08b") for x in raw)
    rows = []
    for _ in FIELDS:
        w = int(bits[:3], 2) + 1
        if len(bits) < 3 + 4 * w:
            raise ValueError("length")
        bits = bits[3:]
        rows.append([int(bits[j * w : (j + 1) * w], 2) for j in range(4)])
        bits = bits[4 * w :]
    if "1" in bits or len(bits) > 7:
        raise ValueError("padding")
    return np.array(rows)


def evaluate(root):
    weights = unpack(root / "policy8.bin", 8)
    raw = compact(weights)
    (root / "small.bin").write_bytes(raw)
    y = expand(raw)
    masks = np.array(list(itertools.product([0, 1], repeat=len(FIELDS))))
    delta = masks @ weights - masks @ y
    assert (delta == delta[:, :1]).all()
    a, _ = samples(733, 16000)
    trained = set(map(tuple, a))
    x, t = samples(85217, 100000)
    z = x @ y
    ok = (z.argmax(1) == t) & ((z == z.max(1, keepdims=True)).sum(1) == 1)
    novel = np.array([tuple(row) not in trained for row in x])
    failures = np.unique(np.column_stack([x, t])[~ok], axis=0)
    q = np.array([list(observe(c["request"], c["rows"]).values()) for c in panel()])
    return dict(
        bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        verified=len(masks),
        panel_patterns=len(set(map(tuple, q))),
        panel_unseen=sum(tuple(row) not in trained for row in q),
        n=len(x),
        correct=int(ok.sum()),
        novel=int(novel.sum()),
        novel_correct=int((novel & ok).sum()),
        false_answer=int(
            (
                (z.argmax(1) == 0)
                & (t != 0)
                & ((z == z.max(1, keepdims=True)).sum(1) == 1)
            ).sum()
        ),
        failures=failures.tolist(),
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=1))
