"""Local integrity checks on the candidate, token boundaries and parity inputs."""

from pathlib import Path
import json, sys
import numpy as np
from model import BANDS, HERE, LIMIT, open_model, mx, samples
from adapt import examples
from readback import fresh


def test(root, shipped):
    folder = root / "mixed"
    size = (
        sum(p.stat().st_size for p in folder.iterdir())
        + (root / "copy.safetensors").stat().st_size
    )
    assert size < shipped.stat().st_size == LIMIT
    m, t, choose = open_model(folder)
    banks = m.model.embed_tokens
    assert sum(hi - lo for lo, hi, _ in BANDS) == len(t) == 262144
    assert len(m.layers) == 26
    for l in m.layers:
        for b, names, bits in [(l.self_attn, "q k v o", 4), (l.mlp, "gate up down", 3)]:
            for name in names.split():
                proj = getattr(b, name + "_proj")
                assert proj.bits == bits and proj.group_size == 128
    ids = mx.array([k for lo, hi, _ in BANDS for k in (lo, hi - 1)])
    rows = banks(ids)
    # Independently dequantize each bank at both boundaries. Check the full
    # output projection addresses the same rows, including the last token.
    for i, (bank, (lo, hi, bits)) in enumerate(zip(banks.banks, BANDS, strict=True)):
        assert bank.bits == bits and bank.num_embeddings == hi - lo
        assert mx.array_equal(
            rows[i * 2 : i * 2 + 2], bank(mx.array([0, hi - lo - 1]))
        ).item()
    logits = banks.as_linear(rows)
    assert logits.shape == (8, len(t))
    np.testing.assert_allclose(
        np.array(logits[:, ids].astype(mx.float32)),
        np.array(rows.astype(mx.float32)) @ np.array(rows.astype(mx.float32)).T,
        atol=0.02,
        rtol=0.03,
    )
    known = {q.lower().rstrip("?.!") for q, _ in samples()}
    ops = json.loads((HERE / "intents.json").read_text())
    held = {q.lower().rstrip("?.!") for qs in ops.values() for q in qs}
    assert len(held) == 36 and not held & known
    pairs = list(examples())
    assert len(pairs) == 1024
    assert not set(a for q, a in pairs) & {a for _, a, _ in fresh()}
    assert not set(q for q, a in pairs) & {q for q, _, _ in fresh()}
    print("layout, tied lookup, train/test separation, size checked", size)


if __name__ == "__main__":
    test(Path(sys.argv[1]), Path(sys.argv[2]))
