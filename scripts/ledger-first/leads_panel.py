"""Compare frozen evidence and use only the existing local mock grader."""

import sys
from pathlib import Path

from leads_luna import MAIN
from temporal_evaluate import evaluate, grade

if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:])
    if sys.argv[1] == "grade":
        grade(lab, base, overlay, MAIN)
    else:
        assert sys.argv[1] == "coverage"
        evaluate(lab, base, hybrid, overlay, MAIN)
