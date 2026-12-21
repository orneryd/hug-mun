"""Verify the newly read native relationship spans against the frozen inventory."""

import csv
import json
import sys
from pathlib import Path

from measure import sha


def run(graph, notes):
    with (notes / "action-rows/inventory.csv").open() as f:
        hashes = {r["scope"]: r["graph"] for r in csv.DictReader(f)}
    dest = graph / "spans"
    dest.mkdir()
    with (graph / "actions.jsonl").open() as f:
        for row in map(json.loads, f):
            k = row["scope"]
            path = dest / (k + ".json")
            path.write_text(json.dumps(row, separators=(",", ":")))
            assert sha(path) == hashes.pop(k)
    assert not hashes


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
