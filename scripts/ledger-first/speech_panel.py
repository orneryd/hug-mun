"""Audit only. Attach annotations by blinded order after freezing all predictions."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import sha
from reader import digest, load


def panel(gate, base):
    path = gate / "results/attrition.csv"
    assert (
        sha(path) == "e6a563339262d3fc8588de1d6a3a77d11efe0bb970d597dc9b59d1a7983c313b"
    )
    selected = {x["name"]: x["prior"] for x in load(base / "selected.json")}
    records = {x["uid"]: x for x in load(base / "records.json")}
    result = []
    for x in csv_rows(path):
        if x["retrieved"] == "1" and x["result"] == "no_role":
            name, side = x["name"], x["side"]
            uid = selected[name]["AB".index(side)]["uid"]
            result.append(
                (digest([name, side]), name, side, uid, records[uid]["window"])
            )
    assert len(result) == 124
    return sorted(result)


if __name__ == "__main__":
    for i, (*_, text) in enumerate(panel(*map(Path, sys.argv[1:])), 1):
        print(i, text)
