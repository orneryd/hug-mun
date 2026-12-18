"""Frozen temporal reader and mock judge with the two joint arms."""

import sys
from pathlib import Path

from temporal_evaluate import evaluate, grade, read

MAIN = ["epoch", "guarded", "fallback", "joint", "assisted"]


def run(step, lab, base, hybrid, overlay):
    if step == "read":
        read(lab, MAIN)
    elif step == "grade":
        grade(lab, base, overlay, MAIN)
    else:
        assert step == "coverage"
        evaluate(lab, base, hybrid, overlay, MAIN)


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
