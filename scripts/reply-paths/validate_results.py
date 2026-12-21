"""Check both rubric panels, monotonic additions and protected research controls."""

import csv
import sys
from pathlib import Path


def rows(root, key):
    with (root / (key + ".csv")).open() as f:
        return list(csv.DictReader(f))


def validate(first, more, old=None):
    for root in (first, more):
        totals = {
            (r["metric"], r["arm"]): (
                int(r["n"]),
                int(r["complete"]),
                int(r["hits"]),
                int(r["required"]),
            )
            for r in rows(root, "coverage")
        }
        for (name, arm), counts in totals.items():
            if name.startswith("original_"):
                assert totals[name.replace("original_", "corrected_"), arm] == counts
            if name == "full":
                assert counts[0] == 1733 and counts[-1] == 9894
                if arm == "reports":
                    assert counts[1:3] == (1441, 7490)
        for r in rows(root, "delivery"):
            assert int(r["questions"]) == 2000 and int(r["unscored"]) == 267
        for key in ("incidents", "relays"):
            table = rows(root, key)
            for r in table:
                if r["stage"] == "final":
                    assert dict(r, stage="later31") in table
                assert r["n"] == "18"
                if key == "relays":
                    assert r["abstain"] == r["n"]
    assert all(
        r["lost"] == "0" for r in rows(more, "changes") if r["control"] == "reports"
    )
    if old:
        for file in old.glob("*.csv"):
            new = rows(more, file.stem)
            for r in rows(old, file.stem):
                assert r in new, (file.name, r)
    print("checked aggregates")


if __name__ == "__main__":
    validate(*map(Path, sys.argv[1:]))
