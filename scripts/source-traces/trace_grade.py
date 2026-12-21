"""Check all controls and compare sealed layouts under both rubric views."""

import sys
from pathlib import Path

from build import CONTROLS
from grade_blend import compare
from identity_slots_dates import verify
from repeat import unpack
from score_bridge import coverage
from score_space import grade

from trace_pack import ARMS


def run(s, notes, budget, out, study="source-traces"):
    verify(notes, out, "seal.csv", study)
    grade(
        s,
        notes,
        budget,
        out,
        study,
        (*CONTROLS, *ARMS),
        {k: k for k in CONTROLS},
        "chain-gaps",
        ("tokens", "removed", "added", "changed", "offered", "outside"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("prior", "direct", *ARMS))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
