"""Identical Luna reader on matched search variants and one separate development item."""

import sys
from pathlib import Path

from competing import ARMS
from neighbor_panel import answer
from temporal_evaluate import SCOPES, evaluate, grade

DEMO = ["500K-06-2"]
NAMES = [f"{key}-{i}" for key in sorted(SCOPES) for i in (1, 2)] + DEMO

if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:6])
    if sys.argv[1] == "answer":
        answer(lab, sys.argv[6:] == ["--live"], ARMS, NAMES)
    elif sys.argv[1] == "coverage":
        evaluate(lab, base, hybrid, overlay, ARMS)
    else:
        assert sys.argv[1] == "grade"
        grade(lab, base, overlay, ARMS)
        grade(lab, base, overlay, ARMS, DEMO, "example.csv")
