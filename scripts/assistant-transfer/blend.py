"""Exploratory weight-space residual, exported as the original row format."""

import json
import sys
from pathlib import Path
import numpy as np


def blend(base, new):
    assert base["classes"] == new["classes"] and base["bits"] == new["bits"] == 8
    for k, v in new["rows"].items():
        a = base["rows"].get(k)
        w = np.array(v[1:]) * v[0]
        if a:
            w = 0.80 * np.array(a[1:]) * a[0] + 0.20 * w
        scale = max(np.max(abs(w)) / 127, 1e-8)
        new["rows"][k] = [float(scale), *np.rint(w / scale).astype(int).tolist()]
    return new


if __name__ == "__main__":
    root = Path(sys.argv[2])
    old = json.loads(Path(sys.argv[1]).read_text())
    model = blend(old, json.loads((root / "fused.json").read_text()))
    (root / "residual.json").write_text(json.dumps(model, separators=(",", ":")) + "\n")
