"""Exploratory comparison selected by visible roles before any grading."""

import sys
from pathlib import Path

from clauses import csv_rows
from temporal_evaluate import SCOPES, grade, read


def exposed(lab):
    names = sorted(
        r["name"]
        for r in csv_rows(lab / "decisions.csv")
        if set(r["roles"]) & set("EOM")
    )
    assert len(set(names)) == len(names) == 7
    assert all(n.rsplit("-", 1)[0] not in SCOPES for n in names)
    return names


if __name__ == "__main__":
    lab, base, overlay = map(Path, sys.argv[2:])
    names = exposed(lab)
    arms = ("neutral", "observed")
    if sys.argv[1] == "read":
        read(lab, arms, names)
    else:
        assert sys.argv[1] == "grade"
        grade(lab, base, overlay, arms, names, "exposed.csv")
