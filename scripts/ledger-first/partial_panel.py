"""Run the cached panel and the full temporal ability against both rubric versions."""

import sys
from pathlib import Path

from fields_panel import names
from neighbor_panel import answer
from partial_trial import ARMS
from temporal_evaluate import evaluate, grade

if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:6])
    if sys.argv[1] == "answer":
        answer(lab, sys.argv[6:] == ["--live"], ARMS, names(lab))
    elif sys.argv[1] == "coverage":
        evaluate(lab, base, hybrid, overlay, ARMS)
    else:
        assert sys.argv[1] == "grade"
        grade(lab, base, overlay, ARMS)
        grade(lab, base, overlay, ARMS, names(lab), "temporal.csv")
