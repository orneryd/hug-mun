"""Compare on the shared panel. Count key losses before lexical verification."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from group_compare import compare_folders
from measure import save


def compare(jn, lab):
    out = lab / "output"
    compare_folders(
        {"literal": jn / "literal", "full": out, "multi": lab / "multi/output"},
        out,
        "literal",
    )
    counts = defaultdict(Counter)
    for r in csv_rows(lab / "joins.csv"):
        if r["slot"] == "1":
            counts[r["panel"]]["mentions"] += 1
            counts[r["panel"]]["all_valid"] += int(r["complete"])
        if int(r["status"]):
            c = counts[r["panel"]]
            c["roles"] += 1
            c["anchored"] += int(int(r["anchor"]) > 0)
            c["joined"] += int(r["joined"])
            c["with_object"] += int(int(r["event"]) > 0)
            c["with_actor"] += int(int(r["actor"]) > 0)
    save(out / "join-counts.csv", [dict(panel=k, **v) for k, v in counts.items()])


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
