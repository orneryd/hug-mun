"""Unchanged local reader and mock grader, after freezing reference decisions."""

import sys
from pathlib import Path

from resolve_trial import ARMS
from temporal_evaluate import evaluate, grade, read

MAIN = ["epoch", "guarded", *ARMS]


def main(step, lab, base, hybrid, overlay):
    if step == "read":
        read(lab, MAIN)
    elif step == "grade":
        grade(lab, base, overlay, MAIN)
    else:
        assert step == "coverage"
        evaluate(lab, base, hybrid, overlay, MAIN)


if __name__ == "__main__":
    main(sys.argv[1], *map(Path, sys.argv[2:]))
