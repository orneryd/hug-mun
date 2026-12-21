"""Two fusion paths. The packed variant keeps the fitted head fixed."""

from study import PROJ, model, load, nn, mx, shutil, Path, sys

# Fuse the rank-three up projection, scale and residual. Preserve the
# intermediate BF16 rounding. The down projection still uses MLX matmul.
up_add = mx.fast.metal_kernel(
    name="citation_up_add",
    input_names=["base", "low", "weights"],
    output_names=["out"],
    source="""
    uint i=thread_position_in_grid.x;
    uint w=base_shape[base_ndim-1];
    uint col=i%w;
    uint j=(i/w)*3;
    float dot=float(low[j])*float(weights[col]);
    dot=fma(float(low[j+1]),float(weights[col+w]),dot);
    dot=fma(float(low[j+2]),float(weights[col+2*w]),dot);
    out[i]=bfloat(float(base[i])+4.0f*float(bfloat(dot)));
""",
)


class Fused(nn.Module):
    def __init__(self, proj):
        super().__init__()
        assert proj.scale == 4 and proj.lora_b.shape[0] == 3
        assert proj.lora_a.dtype == proj.lora_b.dtype == mx.bfloat16
        self.linear = proj.linear
        self.a = proj.lora_a
        self.b = proj.lora_b

    def __call__(self, x):
        y = self.linear(x)
        assert y.dtype == x.dtype == mx.bfloat16
        return up_add(
            inputs=[y, x @ self.a, self.b],
            output_shapes=[y.shape],
            output_dtypes=[y.dtype],
            grid=(y.size, 1, 1),
            threadgroup=(256, 1, 1),
        )[0]


def fuse(m, packed):
    for l in m.layers:
        for k in PROJ:
            p = getattr(l.self_attn, k)
            setattr(l.self_attn, k, p.fuse() if packed else Fused(p))
    mx.eval(m.parameters())
    m.eval()
    return m


def open_arm(root, arm):
    if arm == "packed":
        net, t, _ = model.open_model(root / arm)
        net.eval()
        mx.eval(net.parameters())
        return net, t
    net, t = load(root / ("hard" if arm == "kernel" else arm))
    return (fuse(net, False) if arm == "kernel" else net), t


def pack(root):
    folder = root / "packed"
    m, t = load(root / "hard")
    fuse(m, True)
    folder.mkdir()
    for f in ["config.json", "tokenizer.model", "head.npy"]:
        shutil.copyfile(root / "hard" / f, folder / f)
    m.save_weights(str(folder / "model.safetensors"))
    n, _ = open_arm(root, "packed")
    test = mx.array([[2, 300, 5, 106]])
    assert mx.array_equal(m(test), n(test)).item()
    size = sum(p.stat().st_size for p in folder.iterdir())
    assert size < model.LIMIT
    print("packed bytes", size)


def parity(root):
    m, t = load(root / "hard")
    mx.random.seed(105)
    for n in (1, 16, 55):
        mismatches = 0
        for layer in m.layers:
            for k in PROJ:
                p = getattr(layer.self_attn, k)
                x = mx.random.normal((1, n, p.lora_a.shape[0]), dtype=mx.bfloat16)
                a = p(x)
                b = Fused(p)(x)
                mismatches += (a != b).sum().item()
        print(n, "projection mismatches", mismatches)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    mx.set_cache_limit(256 << 20)
    if sys.argv[2] == "pack":
        pack(root)
    else:
        parity(root)
