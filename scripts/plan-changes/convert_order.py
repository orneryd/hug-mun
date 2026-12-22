"""Lossless format conversion of the earlier NumPy arrays for the Go replay."""
import json
import sys
from pathlib import Path

import numpy as np

src, out = map(Path, sys.argv[1:])
out.mkdir()
for path in sorted(src.glob("*.npz")):
    with np.load(path, allow_pickle=False) as raw:
        with (out / (path.stem + ".json")).open("x") as f:
            json.dump({k: raw[k].tolist() for k in ("ids", "dynamic")}, f)
assert len(list(out.glob("*.json"))) == 100
