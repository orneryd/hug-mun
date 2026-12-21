"""Compare the six initial cursors with their longer replays."""

import sys
from pathlib import Path

import numpy as np

from preference import ARMS


def check(first, second):
    names = sorted((first / "depth").glob("*.npz"))
    assert len(names) == 100
    for path in names:
        with np.load(path) as old, np.load(second / "depth" / path.name) as new:
            for k in ["ids", "cues"]:
                assert np.array_equal(old[k], new[k])
            for arm in ARMS:
                for cap, cut in [("32000", 1), ("128000", 64)]:
                    key = cap + arm
                    depth = new[key]
                    assert np.array_equal(old[key], np.where(depth <= cut, depth, 255))
                    assert np.array_equal(old[key + "cost"], new[key + "cost"][:, :cut])
    print("100 identical prefixes")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
