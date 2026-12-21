"""Pin the parser controls and chain continuity on the newly ingested rows."""

import csv
import json
import sys
from pathlib import Path


def run(graph, out, notes):
    controls = {
        key: rows
        for k, key, rows in map(
            json.loads, (graph / "syntax.jsonl").read_text().splitlines()
        )
        if k == "test"
    }
    assert controls["0"] == [[15, 2, 7, 12, "after", "VBD", "VBD"]]
    assert controls["1"] == [[17, 9, 0, 6, "before", "VBD", "VBD"]]
    assert controls["2"][0][-2:] == ["VBP", "VB"]
    assert controls["3"][0][:2] == [21, 8] and not controls["4"]

    def rows(path):
        with path.open() as f:
            return list(csv.DictReader(f))

    prior = {
        (r["cap"], r["group"]): r
        for r in rows(notes / "clause-paths/coverage.csv")
        if r["arm"] == "walk"
    }
    data = rows(out / "coverage.csv")
    for r in data:
        ref = prior[r["cap"], r["group"]]
        assert all(v == ref[key] for key, v in r.items())
    assert len(data) == 60
    assert rows(out / "mapping.csv") == rows(notes / "clause-paths/mapping.csv")
    for r in rows(out / "order.csv"):
        if r["arm"] == "report" and r["cap"] in ("96", "oracle"):
            ref = next(
                x
                for x in rows(notes / "clause-paths/ceiling.csv")
                if x["group"] == "valid"
                and x["mode"] == ("walk" if r["cap"] == "96" else "oracle")
            )
            assert all(
                r[key] == ref[key] for key in ("complete", "ordered", "items", "n")
            )
    assert len(rows(out / "identifiers.csv")) == 12
    print(
        "Control cases, citation rows, prior scores and fictional checkpoints checked"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
