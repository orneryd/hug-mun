"""Apply the exploratory status to the identical synthetic text and time spans."""

import sys
from pathlib import Path

import probe
from dated_clause import read
from local_scope import local


def scoped(row, tokens):
    frame = read(row, tokens)
    return {**frame, "mode": local(frame, row[6], tokens)}


if __name__ == "__main__":
    probe.probes(*map(Path, sys.argv[1:]), classify=scoped)
