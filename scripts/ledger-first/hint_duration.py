"""Post hoc elapsed-day check. Only complete Gregorian dates and exact day/week labels."""

import re
import sys
from collections import Counter
from pathlib import Path

from attach_score import gap
from clauses import csv_rows
from hint_panel import ARMS
from measure import save, sha
from reader import load


def days(text):
    found = re.fullmatch(
        r"LLM response should state: (?:(\d+) weeks?(?: and (\d+) days?)?|(\d+) days?)",
        text,
    )
    if not found:
        return None
    return 7 * int(found[1] or 0) + int(found[2] or found[3] or 0)


def compare(b, overlay, lab, out):
    for r in csv_rows(out / "manifest.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    rows = load(lab / "selected.json")
    results = []
    summary = []
    for version, root in (("original", b / "data"), ("corrected-v1", overlay)):
        scores = {a: Counter() for a in ARMS}
        for r in rows:
            scope, num = r["name"].rsplit("-", 1)
            q = load(root / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1]
            expected = days(q["rubric"][0])
            summary_row = {"name": r["name"], "view": version, "target_days": expected}
            for arm in ARMS:
                c = scores[arm]
                c["panel"] += 1
                x, y = r[arm]
                delta = gap(x["date"], y["date"])
                value = abs(delta) if delta is not None else None
                summary_row[arm] = value
                c["full_dates"] += int(value is not None)
                c["day_week_label"] += int(expected is not None)
                if expected is not None and value is not None:
                    c["comparable"] += 1
                    c["equal"] += int(value == expected)
                    c["different"] += int(value != expected)
            results.append(summary_row)
        summary.extend({"view": version, "arm": a, **c} for a, c in scores.items())
    save(out / "durations.csv", summary)
    save(out / "duration-positions.csv", results)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
