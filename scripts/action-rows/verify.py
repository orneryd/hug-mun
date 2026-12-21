"""Confirm that all original rankings and outcome fields survived the extra controls."""

import csv
import json
import sys
from pathlib import Path


def verify(first, final):
    for file in [
        "actions.jsonl",
        "views.json",
        "disputes.json",
        "evidence.jsonl",
        "inventory.csv",
        "pairs.csv",
        "ingestion.csv",
        "projected.csv",
        "incident.csv",
        "controlled.csv",
        "police.csv",
        "clocks.csv",
    ]:
        assert (first / file).read_bytes() == (final / file).read_bytes(), file
    with (first / "selected.jsonl").open() as f, (final / "selected.jsonl").open() as g:
        n = 0
        for x, y in zip(map(json.loads, f), map(json.loads, g), strict=True):
            assert x["scope"] == y["scope"]
            for a, b in zip(x["answers"], y["answers"], strict=True):
                assert all(b[k] == v for k, v in a.items())
                n += 1
        assert n == 2000
    for file in ["sources.csv", "order.csv"]:
        old = set((first / file).read_text().splitlines())
        current = set((final / file).read_text().splitlines())
        assert old < current
    with (final / "order.csv").open() as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == 39 and all(
            int(r["items"]) == 1536 and int(r["questions"]) == 200 for r in rows
        )


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
