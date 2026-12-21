"""Uniform weight precision ladder and the existing, adapter-free mixed baseline."""

from pathlib import Path
import sys, json, shutil

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "citation-pairs"))
import run
from study import model, mx, nn

swaps = ["vocab", "ffn"]
arms = ["mixed", "q4", "q6", "q8", "base", *swaps]


def allocate(folder, arm, create):
    # Start with the appropriate shapes for strict reload, then restore the
    # saved composite tensor file. Construction checks the shared attention.
    mixed = model.model(folder.parent / "mixed", "reload")
    q4 = uniform(folder.parent / "q4", 4)
    for a, b in zip(mixed.layers, q4.layers, strict=True):
        for proj in ["q_proj", "k_proj", "v_proj", "o_proj"]:
            for part in ("weight", "scales", "biases"):
                u = getattr(getattr(a.self_attn, proj), part)
                v = getattr(getattr(b.self_attn, proj), part)
                assert mx.array_equal(u, v).item()
    if arm == "vocab":
        mixed.model.embed_tokens = q4.model.embed_tokens
    elif arm == "ffn":
        for a, b in zip(mixed.layers, q4.layers, strict=True):
            a.mlp = b.mlp
    else:
        raise ValueError(arm)
    if not create:
        mixed.load_weights(str(folder / "model.safetensors"), strict=True)
    mx.eval(mixed.parameters())
    mixed.eval()
    return mixed


def uniform(folder, bits, source=None):
    if source:
        m = model.model(source, "bf16")
    else:
        m = model.Model(
            model.ModelArgs.from_dict(json.loads((folder / "config.json").read_text()))
        )
        m.sanitize({})

    def pack(block, key, embedding=False):
        w = getattr(block, key).weight
        cls = nn.QuantizedEmbedding if embedding else nn.QuantizedLinear
        n, d = w.shape
        q = (
            cls(n, d, group_size=128, bits=bits)
            if embedding
            else cls(d, n, False, group_size=128, bits=bits)
        )
        if source:
            packs = [
                model.fit_groups(w[i : i + 4096], bits, 128) for i in range(0, n, 4096)
            ]
            q.weight, q.scales, q.biases = [
                mx.concatenate(parts) for parts in zip(*packs)
            ]
            mx.eval(q.parameters())
        setattr(block, key, q)

    pack(m.model, "embed_tokens", True)
    for layer in m.layers:
        for block, names in [(layer.self_attn, "q k v o"), (layer.mlp, "gate up down")]:
            for key in names.split():
                pack(block, key + "_proj")
    if not source:
        m.load_weights(str(folder / "model.safetensors"), strict=True)
    mx.eval(m.parameters())
    m.eval()
    return m


def size(root, arm):
    dest = root / arm
    source = root / "base"
    if arm.startswith("q") or arm in swaps:
        dest.mkdir()
        for name in ["tokenizer.model", "config.json"]:
            shutil.copyfile(source / name, dest / name)
        m = (
            allocate(dest, arm, True)
            if arm in swaps
            else uniform(dest, int(arm[1:]), source)
        )
        ids = mx.array([[2, 105, 236743, 262143, 106]])
        expected = m(ids)
        mx.eval(expected)
        m.save_weights(str(dest / "model.safetensors"))
        del m
        m = allocate(dest, arm, False) if arm in swaps else uniform(dest, int(arm[1:]))
        assert mx.array_equal(expected, m(ids)).item()
    else:
        m = model.model(dest, "reload" if arm == "mixed" else "bf16")
    t = model.sp.SentencePieceProcessor(model_file=str(dest / "tokenizer.model"))
    model.fit(dest, m, t)
    files = ["model.safetensors", "tokenizer.model", "config.json", "head.npy"]
    info = {n: [(dest / n).stat().st_size, model.digest(dest / n)] for n in files}
    print(arm, sum(a[0] for a in info.values()), flush=True)
    (root / f"size-{arm}.json").write_text(json.dumps(info, indent=1) + "\n")


def open_arm(root, arm):
    path = root / arm
    if arm in swaps:
        m = allocate(path, arm, False)
    elif arm.startswith("q"):
        m = uniform(path, int(arm[1:]))
    else:
        m = model.model(path, "reload" if arm == "mixed" else "bf16")
    return m, model.sp.SentencePieceProcessor(model_file=str(path / "tokenizer.model"))


def pick_and_copy(m, t):
    assert all(len(t.encode(x)) == 1 for x in "AB")
    labels = mx.array([t.encode(x)[0] for x in "AB"])
    for case in json.loads((run.HERE / "binding.json").read_text()):
        obs = []
        for rows in [case["lines"], case["lines"][::-1]]:
            q = (
                "Which row answers the request? Output A or B only.\nA. "
                + rows[0]
                + "\nB. "
                + rows[1]
                + "\nRequest: "
                + case["copy"]
                + "\nOutput the row letter only."
            )
            h = m.model(mx.array([run.prompt(t, q)]))[:, -1, :]
            logits = m.model.embed_tokens.as_linear(h)[0, labels].tolist()
            answer = run.generate(m, t, "\n".join([*rows, case["copy"]]))
            obs.append(dict(scores=logits, copy=answer))
        yield obs


if __name__ == "__main__":
    mx.set_cache_limit(256 << 20)
    assert mx.default_device() == mx.gpu
    root, routers = map(Path, sys.argv[1:3])
    run.open_arm = open_arm
    run.bindings = pick_and_copy
    for arm in sys.argv[3:]:
        if arm not in ["2", "8"]:
            assert arm in arms
            if not (root / f"size-{arm}.json").exists():
                size(root, arm)
        run.run(root, routers, arm)
        print("complete", arm, flush=True)
        mx.clear_cache()
