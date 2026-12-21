"""Calibrate precision, fit paired adapters, and reload only saved parameters."""

import sys, json, time, random, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mixed-precision"))
import model
from model import mx, nn, sp, OPS, np
from adapt import batch, loss, optim, LoRALinear, tree_flatten

PROJ = ("q_proj", "k_proj", "v_proj", "o_proj")
ARMS = ("unpaired", "paired", "restored")


def instruction(task, rows, choice):
    if choice:
        return f"Pick the matching record. Reply A or B only.\nA. {rows[0]}\nB. {rows[1]}\n{task}"
    return "\n".join(rows) + "\n" + task


def records(seed, n, paired, cal=False):
    rng = random.Random(seed)
    names = (
        "dahlia acacia poppy aloe yarrow lilac iris primrose"
        if cal
        else "spoke knob basket door button frame camera cart bicycle bulb ship van wheel cat dog desk shelf drawer ramp porch roof fuse plug phone dam radio vent nail lid hinge bell ticket code photo mat tray fan cable leaf rail flower jar cupboard board broom mirror charger matting wheelbarrow"
    ).split()
    states = (
        "violet|cyan|teal|pink|amber|magenta|indigo|green"
        if cal
        else "in repair|idle|pending|cleared|new|old|assigned|on time|by the door|damaged|out of fuel|in transit|empty|lost|open|not delivered|moved|closed|paid|waiting|awaiting delivery|retrieved|on loan|in review|overdue|relocated|downstairs|blocked|upstairs|ready|checked out|paused|returned|requested|on the counter|wrapped|out of ink|in stock"
    ).split("|")
    for _ in range(n):
        for choice in (True, False):
            for j in range(2):
                first = rng.randrange(2)
                for turn in range(2):
                    if not paired or turn == 0:
                        keys = rng.sample(names, 2)
                        answers = [
                            f"{s} [{rng.choice('JK' if cal else 'ABCDFGHLMNPQRS')}{i}]"
                            for s, i in zip(
                                rng.sample(states, 2), rng.sample(range(100, 1000), 2)
                            )
                        ]
                        task = rng.choice(
                            [
                                "Which entry describes {}?",
                                "Which row is for {}?",
                                "Find the item {}.",
                            ]
                            if choice
                            else [
                                "Give only the status and bracketed reference of {}.",
                                "Copy the state and citation of {} without the name.",
                                "For {}, return only the value with the source in brackets.",
                            ]
                        ).format(keys[0])
                    pos = first ^ turn
                    rows = [k + ": " + a for k, a in zip(keys, answers)]
                    yield (
                        instruction(task, rows[::-1] if pos else rows, choice),
                        "AB"[pos] if choice else answers[0],
                    )


def replace(m, i, source=None):
    block = m.layers[i].self_attn
    old = []
    for key in PROJ:
        linear = getattr(block, key)
        old.append(linear)
        n, k = linear.weight.shape
        q = nn.QuantizedLinear(k * 8, n, False, group_size=128, bits=6)
        if source is not None:
            w = source[f"model.layers.{i}.self_attn.{key}.weight"]
            q.weight, q.scales, q.biases = model.fit_groups(w, 6, 128)
        setattr(block, key, q)
    return old


def calibrate(root, initial):
    m, t, _ = model.open_model(initial)
    source = mx.load(str(root / "base/model.safetensors"))
    raw = list(records(2759, 3, True, True))
    packs = [batch(raw[i : i + 8], t) for i in range(0, 24, 8)]

    def measure():
        return sum(loss(m, *b).item() for b in packs) / 3

    start = measure()
    values = []
    for i in range(26):
        old = replace(m, i, source)
        values.append(measure())
        for key, value in zip(PROJ, old):
            setattr(m.layers[i].self_attn, key, value)
        print(i, values[-1], flush=True)
    chosen = sorted(range(26), key=values.__getitem__)[:2]
    for i in chosen:
        replace(m, i, source)
    after = measure()
    (root / "calibration.json").write_text(
        json.dumps(
            dict(start=start, loss=values, layers=chosen, combined=after), indent=1
        )
        + "\n"
    )
    folder = root / "restored"
    folder.mkdir()
    for file in ("tokenizer.model", "config.json"):
        shutil.copyfile(initial / file, folder / file)
    (folder / "layout.json").write_text(json.dumps(dict(six=chosen, rank=3)))
    m.save_weights(str(folder / "model.safetensors"))


def attach(m):
    m.freeze()
    for layer in m.layers:
        for k in PROJ:
            b = layer.self_attn
            setattr(b, k, LoRALinear.from_base(getattr(b, k), r=3, scale=4))
    params = tree_flatten(m.trainable_parameters())
    assert len(params) == 208 and all("lora_" in k for k, v in params)


def load(folder, trained=True):
    layout = json.loads((folder / "layout.json").read_text())
    args = model.ModelArgs.from_dict(json.loads((folder / "config.json").read_text()))
    m = model.Model(args)
    m.sanitize({})
    m.model.embed_tokens = model.Split(None, False)
    for l in m.layers:
        for b, names, bits in [
            (l.self_attn, PROJ, 4),
            (l.mlp, ("up_proj", "gate_proj", "down_proj"), 3),
        ]:
            for k in names:
                n, d = getattr(b, k).weight.shape
                setattr(
                    b, k, nn.QuantizedLinear(d, n, False, group_size=128, bits=bits)
                )
    for i in layout["six"]:
        replace(m, i)
    m.load_weights(str(folder / "model.safetensors"), strict=True)
    mx.random.seed(85)
    attach(m)
    if trained:
        w = mx.load(str(folder / "adapter.safetensors"))
        assert set(w) == set(k for k, _ in tree_flatten(m.trainable_parameters()))
        m.load_weights(list(w.items()), strict=False)
    mx.eval(m.parameters())
    m.eval()
    return m, sp.SentencePieceProcessor(model_file=str(folder / "tokenizer.model"))


def train(root, initial, arm):
    folder = root / arm
    if arm != "restored":
        folder.mkdir()
        for file in ("tokenizer.model", "config.json", "model.safetensors"):
            shutil.copyfile(initial / file, folder / file)
        (folder / "layout.json").write_text(json.dumps(dict(six=[], rank=3)))
    m, t = load(folder, False)
    m.train()
    optimizer = optim.AdamW(learning_rate=0.0006, weight_decay=0.01)
    grad = nn.value_and_grad(m, loss)
    rows = list(records(4711, 128, arm != "unpaired"))
    start = time.monotonic()
    for step in range(128):
        if step == 96:
            optimizer.learning_rate = 0.00015
        val, g = grad(m, *batch(rows[step * 8 : step * 8 + 8], t))
        g, norm = optim.clip_grad_norm(g, 1.0)
        optimizer.update(m, g)
        mx.eval(val, norm, m.trainable_parameters(), optimizer.state)
        if step % 8 == 0 or step == 127:
            print(
                step,
                val.item(),
                time.monotonic() - start,
                mx.get_peak_memory(),
                flush=True,
            )
    mx.save_safetensors(
        str(folder / "adapter.safetensors"),
        {k: v.astype(mx.bfloat16) for k, v in tree_flatten(m.trainable_parameters())},
    )
    m, t = load(folder)
    model.fit(folder, m, t)
    size = sum(f.stat().st_size for f in folder.iterdir())
    print("total bytes", size, flush=True)
    assert size < model.LIMIT


if __name__ == "__main__":
    mx.random.seed(85)
    mx.set_cache_limit(256 << 20)
    root, initial = map(Path, sys.argv[1:3])
    if sys.argv[3] == "calibrate":
        calibrate(root, initial)
    else:
        train(root, initial, sys.argv[3])
