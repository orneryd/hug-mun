"""Fit only operation selection. Run on Metal with mlx 0.33.0 and numpy 2.5.5."""

import hashlib
import json
import re
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

SOURCE = Path(__file__).with_name("training.jsonl")
OPS = [
    "now",
    "at",
    "before",
    "after",
    "history",
    "evidence",
    "resolve",
    "count",
    "list",
    "related",
    "schema",
    "recall",
    "discover",
    "store",
    "link",
    "tasks",
    "clarify",
    "skip",
]
EXTRA = {
    "now": "present condition|current update|latest situation|state at present|standing now|latest known status|condition as of today|status right now|current circumstances|present state",
    "history": "all transitions|record of prior changes|previous conditions|sequence of updates|past and present states|chronological list|historical changes|timeline|earlier updates|progression over time",
    "recall": "stored attributes|all recorded properties|contents of the record|whole entry|complete profile|full record|entire database entry|saved fields|all details on file|raw node",
    "evidence": "supporting quotation|evidence for the current update|verbatim source|original passage|supporting document|source behind the report|proof of the state|citation for the condition|source text|basis for the status",
    "resolve": "registered identity|full title|alias definition|official name|expanded name",
    "related": "outbound links|related identifiers|adjacent objects|neighbors|connected entities",
    "count": "number of entries|total size|count|quantity|population",
    "list": "list of members|identifiers|roster|individual entries|names of members",
}


def samples():
    rows = [
        (r["question"], r["operation"])
        for r in map(json.loads, SOURCE.read_text().splitlines())
    ]
    for op, phrases in EXTRA.items():
        for phrase in phrases.split("|"):
            for frame in (
                "Could you retrieve the {} for [term]?",
                "For [term] I want the {}.",
                "I am interested in its {}.",
            ):
                rows.append((frame.format(phrase), op))
    # Exploratory paired supplement. Vary the requested projection independently
    # of the shared topic, the verb frame and the presence of an alias.
    for topic in (
        "status",
        "state",
        "condition",
        "reported status",
        "latest condition",
        "standing",
    ):
        for frame in (
            "Find {} for [term].",
            "I would like {}.",
            "Can I check {} of [term]?",
            "Give me {}.",
            "Please return {} about [term].",
        ):
            for op, noun in [
                ("now", "the " + topic),
                ("now", "only the " + topic + " value"),
                ("evidence", "the source for the " + topic),
                ("history", "the history of the " + topic),
                ("evidence", "proof of the " + topic),
                ("history", "all changes to the " + topic),
            ]:
                rows.append((frame.format(noun), op))
    rows = list(dict.fromkeys(rows))
    assert len(set(rows)) == len(rows)
    return rows


def signals(text):
    words = re.findall(
        r"[a-z]+", text.lower().replace("[term]", " ").replace("[date]", " datevalue ")
    )
    f = Counter(words)
    for a, b in pairwise(words):
        f[a + " " + b] += 0.6
    for w in words:
        t = "^" + w + "$"
        for n in (3, 4):
            for start in range(len(t) - n + 1):
                f["~" + t[start : start + n]] += 0.22
    return f


def fit(out):
    import mlx.core as mx
    import mlx.optimizers as optim
    import numpy as np
    from mlx import nn

    rows = samples()
    X = [signals(q) for q, _ in rows]
    keys = sorted(set().union(*X))
    x = np.array([[d.get(k, 0.0) for k in keys] for d in X], dtype=np.float32)
    x = mx.array(x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6))
    y = mx.array([OPS.index(op) for _, op in rows])
    print(len(rows), len(keys), mx.default_device())
    for bits in (2, 8):
        w = mx.zeros((len(keys), len(OPS)))

        def quant(m, bits=bits):
            if bits == 2:
                scale = mx.maximum(
                    mx.max(mx.abs(m), axis=1, keepdims=True) * 0.68, 1e-8
                )
                q = mx.clip(mx.round(m / scale), -1, 1)
            else:
                scale = mx.maximum(mx.max(mx.abs(m), axis=1, keepdims=True) / 127, 1e-8)
                q = mx.round(m / scale)
            return scale, q

        def loss(m):
            scale, q = quant(m)
            ste = m + mx.stop_gradient(scale * q - m)
            return (
                nn.losses.cross_entropy(x @ ste, y, reduction="mean")
                + 0.00001 * mx.square(m).sum()
            )

        step = mx.value_and_grad(loss)
        opt = optim.Adam(learning_rate=0.04)
        for _ in range(360):
            value, grad = step(w)
            w = opt.apply_gradients({"w": grad}, {"w": w})["w"]
            mx.eval(w, opt.state, value)
        scale, q = quant(w)
        model = {
            "format": "hug-mun-router-v1",
            "bits": bits,
            "classes": OPS,
            "train_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "examples": len(rows),
            "rows": {
                k: [s[0], *v]
                for k, s, v in zip(
                    keys, scale.tolist(), q.astype(mx.int32).tolist(), strict=True
                )
            },
        }
        path = out / f"router-{bits}.json"
        path.write_text(json.dumps(model, separators=(",", ":")) + "\n")
        print(
            bits,
            path.stat().st_size,
            hashlib.sha256(path.read_bytes()).hexdigest(),
            mx.sum(mx.argmax(x @ (scale * q), axis=1) == y).item(),
        )


def classify(m, text):
    scores = [0.0] * len(OPS)
    for k, v in sorted(signals(text).items()):
        row = m["rows"].get(k)
        if row:
            for i, w in enumerate(row[1:]):
                scores[i] += row[0] * w * v
    return OPS[scores.index(max(scores))] if max(scores) > 0 else "clarify"


if __name__ == "__main__":
    fit(Path(sys.argv[1]))
