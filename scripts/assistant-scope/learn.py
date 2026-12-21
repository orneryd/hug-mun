"""Fit auxiliary scope and time objectives and fold into the native 18-column format."""

import sys, json, hashlib
from pathlib import Path
from collections import Counter
import numpy as np

PREV = Path(__file__).resolve().parent.parent / "assistant-transfer"
sys.path.insert(0, str(PREV))
from fit import curriculum, train

# Independent frames vary subject placement without using graph facts.
topics = {
    "now": "still available|working at the moment|currently ready|as of right now|in service again|the latest known position|presently in operation|remains offline|last recorded state|up to date status|usable again|the most recent news|still waiting for repairs|good to go|operating normally today",
    "history": "the full sequence of changes|a chronological account|the past stages|a rundown over time|a dated log of transitions|how this came to be|how things developed|the earlier and later conditions|the story so far|each stage in turn|a timeline of states|its status at every stage|the progression up to today|what happened along the way|what it went through",
    "recall": "the complete set of stored fields|all attribute names and values|the database row in full|the entire stored object|the raw entry with every field|the entry without omissions|all saved keys and values|every attribute|the complete details on file|all stored fields together|its record from top to bottom|all the data in the node|every property and its value|the full contents on file|an unabridged record",
    "evidence": "original wording|documentation that backs this|how you know this|the lines that prove it|what the operator wrote|a supporting statement|where you got this information|the basis for your answer|a way to verify this|the original words|the quoted text|the exact passage|the reference for your claim|what the source says|the text behind the finding",
    "at": "the position as of [date]|the entry's condition on [date]|how it stood on [date]|the single status for [date]|the point in time [date]|its latest state as of [date]",
    "clarify": "just one unnamed field|only part of the record|nothing from the report|neither sources nor details|no full record|omit the quotation|exclude the whole entry|no timeline please|except for a few fields|a subset of properties",
}


def examples():
    rows = curriculum()
    for op, phrases in topics.items():
        for phrase in phrases.split("|"):
            for frame in (
                "For [term], {} please.",
                "Tell me about [term]. I want {}.",
                "Regarding [term]: {}?",
                "Can I see {} for [term]?",
            ):
                rows.append((frame.format(phrase), op))
    for op, phrases in {
        "now": "Is [term] working today|Can we run [term] again|Does [term] remain unavailable|Has [term] been restored yet|Is [term] still out of commission|How is [term] looking|Can we put [term] back to work|What do you have as the last known condition of [term]",
        "history": "What path brought [term] to its current condition|How did [term] reach this point|Trace [term] through the years|What happened at each phase of [term]",
        "evidence": "How could I check your statement on [term]|Who or what backs the news of [term]|Where did you learn that about [term]|Where can I verify the claim about [term]",
    }.items():
        for phrase in phrases.split("|"):
            rows.append((phrase + "?", op))
    return list(dict.fromkeys(rows))


def fit(out):
    import mlx.core as mx
    from mlx import nn, optimizers

    data = examples()
    print(
        mx.default_device(),
        len(data),
        Counter(o for _, o in data),
        hashlib.sha256(json.dumps(data).encode()).hexdigest(),
    )
    features = [train.signals(q) for q, _ in data]
    keys = sorted(set().union(*features))
    X = np.array(
        [[row.get(k, 0.0) for k in keys] for row in features], dtype=np.float32
    )
    x = mx.array(X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6))
    y = mx.array([train.OPS.index(op) for _, op in data])
    # State projection can be one day or a history. Evidence here concerns today's claim.
    scope = mx.array([0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 2, 2])
    time = mx.array([0, 1, 2, 3, 4, 0] + [5] * 12)
    for name, aux in (("flat", False), ("joint", True)):
        w = mx.zeros((len(keys), 28 if aux else 18))

        def fold(a):
            if not aux:
                return a
            return a[:, :18] + 0.35 * (a[:, 18:22][:, scope] + a[:, 22:][:, time])

        def quant(a):
            s = mx.maximum(mx.max(mx.abs(a), axis=1, keepdims=True) / 127, 1e-8)
            return s, mx.round(a / s)

        def loss(a):
            u = fold(a)
            s, q = quant(u)
            ce = nn.losses.cross_entropy
            v = ce(x @ (u + mx.stop_gradient(s * q - u)), y, reduction="mean")
            if aux:
                v += 0.35 * (
                    ce(x @ a[:, 18:22], scope[y], reduction="mean")
                    + ce(x @ a[:, 22:], time[y], reduction="mean")
                )
            return v + 1e-5 * mx.square(a).sum()

        opt = optimizers.Adam(learning_rate=0.04)
        grad = mx.value_and_grad(loss)
        for _ in range(360):
            value, g = grad(w)
            w = opt.apply_gradients({"w": g}, {"w": w})["w"]
            mx.eval(w, opt.state, value)
        s, q = quant(fold(w))
        scores = np.array(x @ (s * q))
        assert np.isfinite(scores).all()
        print(name, len(keys), float(value), sum(scores.argmax(1) == np.array(y)))
        model = {
            "format": "hug-mun-router-v1",
            "bits": 8,
            "classes": train.OPS,
            "rows": {
                k: [float(a), *b]
                for k, a, b in zip(
                    keys, np.array(s).ravel(), np.array(q).astype(int).tolist()
                )
            },
        }
        (out / (name + ".json")).write_text(
            json.dumps(model, separators=(",", ":")) + "\n"
        )


if __name__ == "__main__":
    fit(Path(sys.argv[1]))
