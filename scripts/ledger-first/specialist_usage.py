"""Summarize a private run without exporting text, keys or provider IDs."""

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from measure import save


def summarize(lab, out):
    calls = {
        r["request"]: (r["corpus"], r["kind"]) for r in csv_rows(lab / "passes.csv")
    }
    for path, mode in [(lab, "full"), (lab / "multi", "multi")]:
        for r in csv_rows(path / "changes.csv"):
            assert r["request"] not in calls
            calls[r["request"]] = ("selector", mode)
    totals = defaultdict(Counter)
    seen = set()
    c = sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        for h, status, cost, meta in c.execute(
            "SELECT hash,status,cost,info FROM calls"
        ):
            seen.add(h)
            row = totals[calls[h] + (status,)]
            row["calls"] += 1
            row["microdollars"] += cost
            usage = json.loads(meta).get("usage", {})
            for field in ("input_tokens", "output_tokens"):
                row[field] += usage.get(field, 0)
        assert seen == calls.keys()
    finally:
        c.close()
    save(
        out,
        [
            dict(panel=p, stage=k, status=s, **x)
            for (p, k, s), x in sorted(totals.items())
        ],
    )


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
