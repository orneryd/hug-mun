"""Train a small adapter for copying one record from a pair. No graph inputs."""

import random, sys, time
from pathlib import Path
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm.tuner.lora import LoRALinear
from model import mx, nn, open_model, LIMIT


def attach(m):
    m.freeze()
    for layer in m.layers:
        block = layer.self_attn
        for name in ("q_proj", "k_proj", "v_proj", "o_proj"):
            setattr(
                block, name, LoRALinear.from_base(getattr(block, name), r=6, scale=4)
            )
    params = tree_flatten(m.trainable_parameters())
    assert len(params) == 208 and all(
        k.endswith(("lora_a", "lora_b")) for k, _ in params
    )


def examples():
    r = random.Random(6352)
    names = "bay badge collar cabinet sleeve supply flag cabin ferryboat cove scooter disk door crane bin tyre loop bench aisle bell canal drum recorder deck yard lens oven dryer sill bayou floor freezer coil switch cork meter cranehouse hatch".split()
    states = "usable|unavailable|moved|signed off|missing|in the shed|sold|not returned|disabled|awaiting parts|approved|upstairs|parked|dispatched|queued|pending review|assigned|out for repair|working|paused|unknown|out of ink|jammed|on the rack|damaged|counted|stored|checked out".split(
        "|"
    )
    for _ in range(1024):
        keys = r.sample(names, 2)
        vals = r.sample(states, 2)
        ans = [
            f"{v} [{r.choice('ABCDFGHJKLMNPQRS')}{i}]"
            for v, i in zip(vals, r.sample(range(100, 1000), 2))
        ]
        table = "\n".join(n + ": " + a for n, a in zip(keys, ans))
        j = r.randrange(2)
        task = r.choice(
            [
                "Return only the status and bracketed citation for {}.",
                "What is the state of {}? Give just its value and source in brackets.",
                "For {}, copy the value with the reference exactly. Leave off the name.",
                "Give only the condition and source of {} as written.",
            ]
        ).format(keys[j])
        yield (task + "\n" + table if r.randrange(2) else table + "\n" + task), ans[j]


def batch(rows, t):
    tokens = []
    pairs = []
    targets = []
    for i, (q, a) in enumerate(rows):
        prompt = [2] + t.encode(
            "<start_of_turn>user\n" + q + "<end_of_turn>\n<start_of_turn>model\n"
        )
        reply = t.encode(a) + [106]
        seq = prompt + reply[:-1]
        assert len(seq) <= 96
        tokens.append(seq + [0] * (96 - len(seq)))
        pairs.extend(range(96 * i + len(prompt) - 1, 96 * i + len(seq)))
        targets.extend(reply)
    return mx.array(tokens), mx.array(pairs), mx.array(targets)


def loss(m, x, indices, labels):
    h = m.model(x).reshape(-1, 1152)[indices]
    logits = m.model.embed_tokens.as_linear(h).astype(mx.float32)
    return nn.losses.cross_entropy(logits, labels, reduction="mean")


def adapt(root):
    mx.random.seed(85)
    mx.set_cache_limit(256 << 20)
    folder = root / "mixed"
    m, t, _ = open_model(folder)
    attach(m)
    m.train()
    optimizer = optim.AdamW(learning_rate=0.0006, weight_decay=0.01)
    grad = nn.value_and_grad(m, loss)
    rows = list(examples())
    start = time.monotonic()
    for step in range(128):
        if step == 96:
            optimizer.learning_rate = 0.00015
        value, g = grad(m, *batch(rows[step * 8 : step * 8 + 8], t))
        g, norm = optim.clip_grad_norm(g, 1.0)
        optimizer.update(m, g)
        mx.eval(value, norm, m.trainable_parameters(), optimizer.state)
        if step % 8 == 0 or step == 127:
            print(
                step,
                round(value.item(), 4),
                round(norm.item(), 3),
                round(time.monotonic() - start, 2),
                mx.get_peak_memory(),
                flush=True,
            )
    file = root / "copy.safetensors"
    mx.save_safetensors(
        str(file),
        {k: v.astype(mx.bfloat16) for k, v in tree_flatten(m.trainable_parameters())},
    )
    count = sum(f.stat().st_size for f in folder.iterdir()) + file.stat().st_size
    print("with adapter", count, "under budget", count < LIMIT)


if __name__ == "__main__":
    adapt(Path(sys.argv[1]))
