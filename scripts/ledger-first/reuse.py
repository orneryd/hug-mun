"""Reuse a local mock pair only when the reader and judge inputs still match."""

import shutil
import sys
from pathlib import Path

from reader import cases, load


def reuse(root, base, hybrid):
    fresh = root / "release"
    for role in ("reader", "judge"):
        (fresh / role).mkdir(exist_ok=True)
    same = 0
    for x, y in zip(cases(root, base, hybrid), cases(fresh, base, hybrid), strict=True):
        assert x[:-1] == y[:-1]
        if x[-1] != y[-1]:
            continue
        for role in ("reader", "judge"):
            src = root / role / (x[0] + ".json")
            dest = fresh / role / src.name
            if dest.exists():
                assert load(src) == load(dest)
            else:
                shutil.copyfile(src, dest)
        same += 1
    print("unchanged answers and grades", same)


if __name__ == "__main__":
    reuse(*map(Path, sys.argv[1:]))
