"""Matched continuation of the frozen paired adapter, with one training intervention."""

import sys, json as json, random, time, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "counter-pairs"))
from pairs import (
    records,
    load,
    mx,
    model,
    nn,
    batch,
    loss,
    tree_flatten,
    optim,
    PROJ as PROJ,
)


def option(lines, subject, correct, foil, index):
    a, b = [correct, foil][:: 1 - 2 * index]
    return (
        "\n".join(lines)
        + f"\nWhich status and source belong to {subject}? Reply A or B.\nA. {a}\nB. {b}",
        "AB"[index],
    )


def examples(hard):
    rng = random.Random(272)
    source = iter(records(1891, 192, True))
    for step in range(96):
        for j in range(4):
            q, ans = next(source)
            next(source)
            if j < 2:
                left, right = [x[3:] for x in q.splitlines()[1:3]]
                key, tgt = left.split(": ")
                other, distractor = right.split(": ")
                if rng.randrange(2):
                    key, other, tgt, distractor = other, key, distractor, tgt
                v, c = tgt.split(" [")
                dv, dc = distractor.split(" [")
                fakev = rng.choice(
                    [
                        "mislaid",
                        "on hold",
                        "unpacked",
                        "in storage",
                        "long gone",
                        "broken",
                        "due",
                        "down",
                    ]
                )
                fakec = f"{rng.choice('ABCDFGHLMNPQRS')}{rng.randrange(100, 1000)}]"
                if fakec in (c, dc):
                    fakec = "L000]"
                foil = (
                    (v + " [" + (dc if hard else fakec))
                    if j == 0
                    else ((dv if hard else fakev) + " [" + c)
                )
                pos = rng.randrange(2)
                # Options reverse while the two records stay fixed.
                for flip in range(2):
                    yield option([left, right], key, tgt, foil, pos ^ flip)
            else:
                left, right, task = q.splitlines()
                for seq in ([left, right], [right, left]):
                    yield "\n".join([*seq, task]), ans


def train(root, arm):
    assert arm in ["hard", "easy"]
    mx.random.seed(85)
    mx.set_cache_limit(256 << 20)
    src = root / "paired"
    dst = root / arm
    dst.mkdir()
    for f in ["layout.json", "model.safetensors", "config.json", "tokenizer.model"]:
        shutil.copyfile(src / f, dst / f)
    net, t = load(src)
    params = tree_flatten(net.trainable_parameters())
    assert len(params) == 208 and all("lora_" in k for k, _ in params)
    net.load_weights([(k, v.astype(mx.float32)) for k, v in params], strict=False)
    net.train()
    opt = optim.AdamW(learning_rate=0.00025, weight_decay=0.01)
    grad = nn.value_and_grad(net, loss)
    rows = list(examples(arm == "hard"))
    assert len(rows) == 768
    start = time.monotonic()
    for step in range(96):
        if step == 72:
            opt.learning_rate = 0.00008
        val, g = grad(net, *batch(rows[step * 8 : step * 8 + 8], t))
        g, norm = optim.clip_grad_norm(g, 1.0)
        opt.update(net, g)
        mx.eval(val, norm, opt.state, net.trainable_parameters())
        if step % 8 == 0 or step == 95:
            print(
                step,
                val.item(),
                time.monotonic() - start,
                mx.get_peak_memory(),
                flush=True,
            )
    mx.save_safetensors(
        str(dst / "adapter.safetensors"),
        {k: v.astype(mx.bfloat16) for k, v in tree_flatten(net.trainable_parameters())},
    )
    net, t = load(dst)
    model.fit(dst, net, t)
    size = sum(p.stat().st_size for p in dst.iterdir())
    assert size < model.LIMIT
    print("bytes", size)


if __name__ == "__main__":
    train(Path(sys.argv[1]), sys.argv[2])
