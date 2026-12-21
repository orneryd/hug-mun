"""Check actual outcome equality with the prior frozen study."""

import csv
import sys
from pathlib import Path


def table(root, name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def check(old, out):
    metrics = table(out, "metrics.csv")
    assert len(metrics) == 2 * 5 * (3 + 2 * 3)
    for row in table(old, "sources.csv"):
        if row["arm"] != "hold_whole" or row["group"] == "valid":
            continue
        name = "complete_sources" if row["group"] == "all" else "reply_sets"
        [x] = [
            m
            for m in metrics
            if m["cap"] == row["cap"]
            and m["metric"] == name
            and m["arm"] == "protected"
        ]
        for a, b in [
            ("n", "n"),
            ("required", "targets"),
            ("got", "found"),
            ("complete", "complete"),
        ]:
            assert x[b] == row[a]
    for row in table(old, "fields.csv"):
        if row["arm"] != "hold_whole":
            continue
        matches = [
            m
            for m in metrics
            if m["metric"] == "user_literal"
            and m["version"] == row["version"]
            and m["cap"] == row["cap"]
        ]
        assert len(matches) == 5
        for x in matches:
            assert (x["found"], x["complete"]) == (row["found"], row["complete"])
    for name in ("incidents.csv",):
        ref = {(r["stage"], r["cap"], r["arm"]): r for r in table(old, name)}
        rows = table(out, name)
        assert len(rows) == 36
        for r in rows:
            if r["arm"] in ("protected", "receipt"):
                key = "local" if r["arm"] == "protected" else r["arm"]
                assert {**r, "arm": key} == ref[r["stage"], r["cap"], key]
    print("Frozen complete-source, role, literal and fictional controls agree.")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
