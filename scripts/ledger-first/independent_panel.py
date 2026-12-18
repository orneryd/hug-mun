"""Combine the frozen primary and amended runs without changing the controls."""

import sys
from pathlib import Path

from clauses import csv_rows
from independent_trial import ARMS
from leads_luna import write
from measure import save
from partial_panel import main
from reader import load

ALL = [*ARMS, "qualified_search", "qualified_chain"]


def join(root):
    alt = root / "adjust"
    control = list(csv_rows(root / "selection.csv"))
    changed = list(csv_rows(alt / "selection.csv"))
    mapping = dict(zip(ARMS[-2:], ALL[-2:], strict=True))
    for a, b in zip(control, changed, strict=True):
        assert (a["name"], a["arm"], a["pairs"]) == (b["name"], b["arm"], b["pairs"])
        if a["arm"] not in mapping:
            assert a == b
    for a, b in mapping.items():
        (root / b).mkdir(exist_ok=True)
        write(root / b / "packets.json", load(alt / a / "packets.json"))
    save(
        root / "joined.csv",
        control
        + [x | {"arm": mapping[x["arm"]]} for x in changed if x["arm"] in mapping],
    )


if __name__ == "__main__":
    if sys.argv[1] == "join":
        join(Path(sys.argv[2]))
    else:
        main(ALL)
