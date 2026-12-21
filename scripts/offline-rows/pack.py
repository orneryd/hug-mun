"""One offline conversion. Runtime uses only the packed image and no Python."""

import hashlib
import sys
from pathlib import Path

import mlx.core as mx
import numpy as np
from recurrent import HGRN


def pack(src, dst):
    raw = (src / "tokenizer.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "bdc45dc7f18a5c55e0dcb36f4f187a7c429d6aaa1693a17d20422b85081642d9"
    )
    assert (
        hashlib.sha256((src / "model.safetensors").read_bytes()).hexdigest()
        == "4a69e11b1c0e748eeea873d70942eaff0fe1603dbb3d0d6b872797ad5658f120"
    )
    model = HGRN(src)
    w = model.weights
    with dst.open("xb") as f:
        f.write(b"HGRN370A")
        f.write(len(raw).to_bytes(4, "little"))
        f.write(raw)

        def emit(x):
            np.asarray(x, dtype="<f4").tofile(f)

        def proj(k):
            emit(w[k + ".norm.weight"])
            mat = np.asarray(w[k + ".weight"])
            scale = np.abs(mat).max()
            assert scale > 0 and ((mat == 0) | (np.abs(mat) == scale)).all()
            emit(scale)
            # Each byte holds two parallel four-bit masks. Group along input.
            signs = mat.reshape(len(mat), -1, 4)
            np.packbits(
                np.concatenate([signs > 0, signs < 0], axis=-1),
                axis=-1,
                bitorder="little",
            ).tofile(f)

        emit(w["model.embeddings.weight"].astype(mx.float32))
        for j in range(24):
            prefix = f"model.layers.{j}."
            emit(model.bounds[j])
            emit(w[prefix + "attn_norm.weight"])
            for k in ("i", "f", "g"):
                proj(prefix + "attn." + k + "_proj")
            emit(w[prefix + "attn.g_norm.weight"])
            proj(prefix + "attn.o_proj")
            emit(w[prefix + "mlp_norm.weight"])
            proj(prefix + "mlp.gate_proj")
            proj(prefix + "mlp.down_proj")
        emit(w["model.norm.weight"])
        proj("lm_head")
    print(dst.stat().st_size, hashlib.sha256(dst.read_bytes()).hexdigest())


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
