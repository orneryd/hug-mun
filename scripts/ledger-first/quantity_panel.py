"""Freeze extra exposure by digest before grading. Local reader and judge only."""

import sys
from pathlib import Path

from clauses import csv_rows
from quantity_trial import ARMS
from reader import digest
from temporal_evaluate import SCOPES, evaluate, grade, read

MAIN = ["epoch", "observed", *ARMS]


def extra(lab):
    names = [
        r["name"]
        for r in csv_rows(lab / "exposure.csv")
        if r["source_ids"] and r["name"].rsplit("-", 1)[0] not in SCOPES
    ]
    return sorted(names, key=digest)[:8]


def main(step, lab, base, hybrid, overlay):
    names = extra(lab)
    print(step, names, flush=True)
    if step == "coverage":
        evaluate(lab, base, hybrid, overlay, MAIN)
    elif step == "read":
        read(lab, MAIN)
        read(lab, ARMS, names)
    else:
        assert step == "grade"
        grade(lab, base, overlay, MAIN)
        grade(lab, base, overlay, ARMS, names, "extra.csv")


if __name__ == "__main__":
    main(sys.argv[1], *map(Path, sys.argv[2:]))
