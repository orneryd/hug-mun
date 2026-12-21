"""Train exclusively on independently generated, abstract graphs."""

import sys, random, hashlib, json
from pathlib import Path
import numpy as np
from policy import observe, pack, unpack, FIELDS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "size-study"))
from contract import decide


def generate(seed, n):
    g = random.Random(seed)
    for j in range(n):
        names = [f"s{seed}_{j}_{i}" for i in range(g.randint(3, 6))]
        rule = g.choice(["one", "many", "strict_order"])
        req = dict(
            at=g.randrange(2, 9),
            known=12,
            rule=rule,
            scope=str(j),
            subject=names[0],
            predicate="p",
            complete=g.random() > 0.12,
        )
        if rule == "strict_order":
            req["target"] = names[-1]
        rows = []
        for i in range(g.randint(0, 8)):
            a, b = g.sample(names, 2)
            if rule != "strict_order":
                a = names[0]
                b = g.choice(names[1:3])
            r = dict(
                scope=str(j),
                id=str(i),
                subject=a,
                predicate="p",
                object=b,
                recorded=i + 1,
                document="d",
                address=str(i),
                quote="t",
                since=g.randint(0, 4),
                until=g.randint(6, 11),
                mode=g.choices(["assert", "deny", "intent"], [7, 2, 1])[0],
                replaces="",
            )
            if g.random() < 0.06:
                r["until"] = 0
            if g.random() < 0.08:
                r["replaces"] = str(g.randint(-1, i - 1))
            rows.append(r)
        yield req, rows


def samples(seed, n):
    x, y = [], []
    for req, rows in generate(seed, n):
        x.append(list(observe(req, rows).values()))
        y.append(
            ["supported", "unknown", "contradiction", "paradox"].index(
                decide(rows, **req)["status"]
            )
        )
    return np.array(x), np.array(y)


def train(root):
    import mlx.core as mx
    from mlx import nn, optimizers

    assert mx.default_device() == mx.gpu
    a, b = samples(733, 16000)
    d, e = samples(929, 4000)
    # Unique patterns get equal weight. No lexical or evaluation data in the fit.
    unique = np.unique(np.column_stack((a, b)), axis=0)
    x = mx.array(unique[:, :-1], mx.float32)
    y = mx.array(unique[:, -1], mx.int32)
    info = {}
    for bits in (1, 2, 8):

        def quant(w):
            if bits == 1:
                return mx.where(w >= 0, 1.0, -1.0)
            if bits == 2:
                return mx.clip(mx.round(w), -1, 1)
            return mx.clip(mx.round(w * 8), -127, 127) / 8

        def loss(w):
            z = w + mx.stop_gradient(quant(w) - w)
            return nn.losses.cross_entropy((x @ z) * 4, y, reduction="mean")

        opt = optimizers.Adam(learning_rate=0.05)
        step = mx.value_and_grad(loss)
        w = mx.zeros((len(FIELDS), 4))
        best = (float("inf"), None)
        for _ in range(900):
            v, g = step(w)
            q = quant(w)
            w = opt.apply_gradients({"w": g}, {"w": w})["w"]
            mx.eval(w, q, opt.state, v)
            if v.item() < best[0]:
                best = (v.item(), np.array(q))
        codes = np.rint(best[1] * (8 if bits == 8 else 1)).astype(int)
        raw = pack(codes, bits)
        path = root / f"policy{bits}.bin"
        path.write_bytes(raw)
        restored = unpack(path, bits)
        assert np.array_equal(restored, codes)

        def score(x, y):
            logits = x @ restored
            return int(
                (
                    (logits.argmax(1) == y)
                    & ((logits == logits.max(1, keepdims=True)).sum(1) == 1)
                ).sum()
            )

        info[bits] = dict(
            train=score(a, b),
            dev=score(d, e),
            bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest(),
        )
    selected = max(info, key=lambda k: (info[k]["dev"], -info[k]["bytes"]))
    record = dict(
        features=FIELDS,
        unique=len(unique),
        patterns_seen_on_dev=len(set(map(tuple, d)) & set(map(tuple, a))),
        dev_patterns=len(set(map(tuple, d))),
        arms=info,
        selected=selected,
    )
    (root / "fit.json").write_text(json.dumps(record, indent=2) + "\n")
    print(record)


if __name__ == "__main__":
    train(Path(sys.argv[1]))
