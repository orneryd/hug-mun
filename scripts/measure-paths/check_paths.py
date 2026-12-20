"""A fresh store for each search block. Verify paths before using any labels."""

import sys
from pathlib import Path

from activity import run
from vehicle_measures import anchored


def check(s, notes, prior, last, out):
    sub = out / "verified"
    sub.mkdir()
    for name in ("observations", "inventory.csv"):
        (sub / name).symlink_to(out / name)
    (sub / "graph").mkdir()
    (sub / "graph/probe").symlink_to(out / "anchor/probe")
    run(s, notes, prior, last, sub, session=anchored)
    assert (out / "seal.csv").read_bytes() == (sub / "seal.csv").read_bytes()


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
