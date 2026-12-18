"""Post-exposure follow-up retaining the initial classification and rubric results."""

import sys
from pathlib import Path

from provenance_ingest import run
from provenance_trial import grade, trial


def replay(f, fields, prior, prev, lab, last, base, overlay, notes):
    run(f, fields, prior, lab, notes, True)
    trial(prior, prev, lab, notes, True)
    grade(lab, prev, last, base, overlay, notes, True)


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
