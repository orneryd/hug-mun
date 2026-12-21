"""Check original arms and the separate protection guarantees before publishing."""

import csv
import json
import sys
from pathlib import Path

from select_reply import BASE


def audit(first, out):
    files = sorted((out / "results").glob("*.json"))
    assert len(files) == 100
    for path in files:
        control = json.loads((first / "results" / path.name).read_text())
        for earlier, later in zip(control, json.loads(path.read_text()), strict=True):
            for cap, packet in earlier.items():
                assert all(later[cap]["arms"][a] == packet["arms"][a] for a in BASE)
    for row in csv.DictReader((out / "roles.csv").open()):
        assert (
            sum(
                int(row[k])
                for k in (
                    "complete",
                    "missing_both",
                    "missing_starter_only",
                    "missing_reply_only",
                )
            )
            == 289
        )
    for row in csv.DictReader((out / "changes.csv").open()):
        if row["arm"].startswith("hold") and row["group"] == "valid":
            assert int(row["lost"]) == 0 and int(row["gained"]) == 0
    cases = json.loads((out / "incidents.json").read_text())
    assert len(cases) == 18 * 3 * 2 * 5
    by_case = {(r["stage"], r["cap"], r["source"], r["arm"]): r for r in cases}
    assert len(by_case) == len(cases)
    for (t, b, k, a), r in by_case.items():
        assert r["decision"] is None and r["bytes"] <= b
        if a == "local":
            retained = by_case[t, b, k, "retain"]["links"]
            assert all(retained[x] == tags for x, tags in r["links"].items() if tags[0])
    print("Original selections and retention checks passed.")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
