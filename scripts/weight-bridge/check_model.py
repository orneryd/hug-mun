"""Short numerical cross-check for the MLX port using the same local weights."""

import sys
from pathlib import Path

import mlx.core as mx
import numpy as np
from tokenizers import Tokenizer

from decode import PROSE
from recurrent import HGRN, serial


def check(folder):
    m = HGRN(folder)
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    positions = 0
    for text in ["The day after Monday is", PROSE[0]]:
        x = mx.array([tok.encode(text).ids])
        full = m(x)
        cache = {}
        partial = mx.concatenate(
            [m(x[:, :-1], cache=cache), m(x[:, -1:], cache=cache)], axis=1
        )
        for y in [m(x, step=serial), partial]:
            a, b = [np.asarray((z @ m.head.T).argmax(-1)) for z in (full, y)]
            np.testing.assert_array_equal(a, b)
        positions += x.shape[1]
    assert positions == 26


if __name__ == "__main__":
    check(Path(sys.argv[1]))
