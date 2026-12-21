"""Cross-check original and adjusted rubrics, provenance and paired outcome arithmetic."""

import csv
import sys
from pathlib import Path


def index(root, file, cols):
    with (root / file).open() as f:
        rows = list(csv.DictReader(f))
    out = {tuple(r[k] for k in cols.split()): r for r in rows}
    assert out and len(out) == len(rows)
    return out


def verify(base, trial):
    keys = "cap cut arm version metric"
    first = index(base, "coverage.csv", keys)
    more = index(trial, "coverage.csv", keys)
    for data in (first, more):
        for k, row in data.items():
            cap, cut, arm, v, m = k
            assert int(row["hits"]) <= int(row["required"])
            if v == "original":
                assert data[cap, cut, arm, "corrected", m] == {
                    **row,
                    "version": "corrected",
                }
            if m == "full":
                assert int(row["complete"]) <= int(
                    data[cap, cut, arm, v, "addresses"]["complete"]
                )
    assert {k: v for k, v in first.items() if k[2] == "whole"} == {
        k: v for k, v in more.items() if k[2] == "whole"
    }
    for (cap, a, v, m), r in index(
        trial, "changes.csv", "cap arm version metric"
    ).items():

        def total(arm, c=cap, w=v, metric=m):
            return int(more[c, "all", arm, w, metric]["complete"])

        assert total(a) - total("review") == int(r["won"]) - int(r["lost"])
        if m == "addresses":
            assert int(r["lost"]) == 0
    for root in (base, trial):
        for (cap, cut, a), r in index(root, "cost.csv", "cap cut arm").items():
            assert int(r["n"]) == 2000 and int(r["charged"]) <= int(cap) * 2000
            if cut != "all":
                assert int(r["rows"]) <= int(cut) * 2000
        data = index(root, "incidents.csv", "stage cap arm")
        for (stage, cap, arm), r in data.items():
            assert r["n"] == "18" and {**r, "arm": "whole"} == data[stage, cap, "whole"]
    print(
        "Coverage, changes, historical control, both rubrics and fictional replays agree."
    )


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
