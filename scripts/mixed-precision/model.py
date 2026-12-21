"""Local Gemma 3 IT packing and operation readout. No remote model code."""

from pathlib import Path
import hashlib, json, sys, shutil, time
import mlx.core as mx
import mlx.nn as nn
import numpy as np
import sentencepiece as sp
from mlx_lm.models.gemma3_text import Model, ModelArgs
from mlx_lm.models.base import create_attention_mask

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "evidence/heimdall-assistant"))
from train import samples, OPS

REV = "5b11413a10db4e486ef16a20101fd028f8f2499c"
HASH = "3d4ef8d71c14db7e448a09ebe891cfb6bf32c57a9b44499ae0d1c098e48516b6"
TOKEN = "1299c11d7cf632ef3b4e11937501358ada021bbdf7c47638d13c0ee982f2e79c"
# Keep common pieces and the byte/character region at higher precision.
BANDS = ((0, 24576, 4), (24576, 235520, 2), (235520, 243712, 4), (243712, 262144, 2))
LIMIT = 396705472


def digest(f):
    with f.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def fetch(base):
    from huggingface_hub import hf_hub_download

    for f in ("config.json", "tokenizer.model", "model.safetensors"):
        hf_hub_download(
            "unsloth/gemma-3-1b-it", f, revision=REV, token=False, local_dir=base
        )
    assert (
        digest(base / "model.safetensors") == HASH
        and digest(base / "tokenizer.model") == TOKEN
    )


def fit_groups(w, bits, g):
    # Choose the clipping range minimizing squared error in each group.
    x = w.astype(mx.float32).reshape(w.shape[0], -1, g)
    peak = mx.abs(x).max(-1, keepdims=True)
    for ratio in (1.0, 0.93, 0.86, 0.79, 0.72, 0.65):
        cut = peak * ratio
        y = mx.clip(x, -cut, cut).reshape(w.shape).astype(w.dtype)
        codes, sc, bias = mx.quantize(y, g, bits)
        approx = mx.dequantize(codes, sc, bias, g, bits).reshape(x.shape)
        cost = mx.square(approx - x).sum(-1)
        if ratio == 1.0:
            low, chosen = cost, y
        else:
            chosen = mx.where(
                (cost < low)[..., None], y.reshape(x.shape), chosen.reshape(x.shape)
            ).reshape(w.shape)
            low = mx.minimum(low, cost)
        mx.eval(low, chosen)
    return mx.quantize(chosen, g, bits)


class Split(nn.Module):
    def __init__(self, source, convert):
        super().__init__()
        self.banks = []
        for lo, hi, bits in BANDS:
            group = 64 if bits == 4 else 128
            bank = nn.QuantizedEmbedding(hi - lo, 1152, group_size=group, bits=bits)
            if convert:
                chunks = [
                    fit_groups(source[i : min(i + 4096, hi)], bits, group)
                    for i in range(lo, hi, 4096)
                ]
                bank.weight, bank.scales, bank.biases = [
                    mx.concatenate(arrays) for arrays in zip(*chunks)
                ]
                mx.eval(bank.parameters())
            self.banks.append(bank)

    def __call__(self, ids):
        result = 0
        for (lo, hi, _), bank in zip(BANDS, self.banks):
            selected = bank(mx.clip(ids - lo, 0, hi - lo - 1))
            result = mx.where(((ids >= lo) & (ids < hi))[..., None], selected, result)
        return result

    def as_linear(self, x):
        return mx.concatenate([b.as_linear(x) for b in self.banks], axis=-1)


def model(folder, mode):
    model = Model(ModelArgs.from_dict(json.loads((folder / "config.json").read_text())))
    if mode != "reload":
        raw = mx.load(str(folder / "model.safetensors"))
        assert len(raw) == 340 and all(a.dtype == mx.bfloat16 for a in raw.values())
        model.load_weights(list(model.sanitize(raw).items()), strict=True)
        assert model.tie_word_embeddings
    else:
        model.sanitize({})
    if mode != "bf16":
        create = mode == "convert"
        net = model.model
        net.embed_tokens = Split(net.embed_tokens.weight, create)
        for layer in model.layers:
            for block, names, bits in [
                (layer.self_attn, "q k v o", 4),
                (layer.mlp, "gate up down", 3),
            ]:
                for name in names.split():
                    key = name + "_proj"
                    w = getattr(block, key).weight
                    q = nn.QuantizedLinear(
                        w.shape[1], w.shape[0], False, group_size=128, bits=bits
                    )
                    if create:
                        q.weight, q.scales, q.biases = fit_groups(w, bits, 128)
                    setattr(block, key, q)
        if not create:
            model.load_weights(str(folder / "model.safetensors"), strict=True)
    mx.eval(model.parameters())
    model.eval()
    return model


def features(m, ids, lengths):
    # Right padding never precedes a scored token. All sequences are short.
    assert ids.shape[1] <= 512
    h = m.model.embed_tokens(ids) * mx.array(1152**0.5, mx.bfloat16)
    mask = create_attention_mask(h, None)
    vec = []
    for i, layer in enumerate(m.layers, 1):
        h = layer(h, mask)
        if i in (13, 26):
            x = mx.fast.rms_norm(h.astype(mx.float32), None, 1e-6)
            active = (mx.arange(ids.shape[1])[None, :] < lengths[:, None])[..., None]
            for v in (
                (x * active).sum(axis=1),
                x[mx.arange(len(lengths)), lengths - 1],
            ):
                vec.append(
                    v / mx.maximum(mx.linalg.norm(v, axis=-1, keepdims=True), 1e-8)
                )
    return mx.concatenate(vec, axis=-1)


def fit(folder, m, t):
    items = sorted(
        [([2] + t.encode(q), OPS.index(op)) for q, op in samples()],
        key=lambda p: len(p[0]),
    )
    X = []
    for i in range(0, len(items), 32):
        batch = items[i : i + 32]
        ids = mx.array([v + [0] * (len(batch[-1][0]) - len(v)) for v, _ in batch])
        X.append(np.array(features(m, ids, mx.array([len(v) for v, _ in batch]))))
    x = np.vstack(X).astype(np.float64)
    y = np.array([k for _, k in items])
    w = x.T @ np.linalg.solve(x @ x.T + 0.03 * np.eye(len(x)), np.eye(len(OPS))[y])
    np.save(folder / "head.npy", w.astype("float32"))
    print("fit", folder.name, len(x), int(((x @ w).argmax(1) == y).sum()), flush=True)


def open_model(folder):
    m = model(folder, "bf16" if folder.name == "base" else "reload")
    t = sp.SentencePieceProcessor(model_file=str(folder / "tokenizer.model"))
    w = mx.array(np.load(folder / "head.npy"))
    mx.eval(w)

    def classify(s):
        ids = [2] + t.encode(s)
        if len(ids) > 512:
            return "clarify"
        x = features(m, mx.array([ids]), mx.array([len(ids)]))
        return OPS[(x @ w).argmax().item()]

    return m, t, classify


def build(root):
    assert mx.default_device() == mx.gpu
    mx.set_cache_limit(256 << 20)
    base = root / "base"
    fetch(base)
    dest = root / "mixed"
    dest.mkdir()
    for f in ("config.json", "tokenizer.model"):
        shutil.copyfile(base / f, dest / f)
    start = time.monotonic()
    m = model(base, "convert")
    print("converted", time.monotonic() - start, flush=True)
    m.save_weights(str(dest / "model.safetensors"))
    ids = mx.array([[2, 105, 2364, 107, 236743, 262143]])
    before = m(ids)
    mx.eval(before)
    del m
    t = sp.SentencePieceProcessor(model_file=str(dest / "tokenizer.model"))
    for folder, mode in [(dest, "reload"), (base, "bf16")]:
        m = model(folder, mode)
        if mode == "reload":
            assert mx.array_equal(before, m(ids)).item()
        fit(folder, m, t)
        del m
    for f in sorted(dest.iterdir()):
        print(f.name, f.stat().st_size, digest(f))
    print(
        "bytes",
        sum(f.stat().st_size for f in dest.iterdir()),
        "peak",
        mx.get_peak_memory(),
        flush=True,
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
