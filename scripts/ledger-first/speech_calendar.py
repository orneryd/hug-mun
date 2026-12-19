"""Exploratory parser sensitivity. The original numeric scorer remains unchanged."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from group_compare import keyed
from hint_duration import days
from measure import save, sha
from reader import load


def broader(text):
    return days(
        re.sub(
            r"^(?:LLM )?[Rr]esponse should (?:state|mention): ",
            "LLM response should state: ",
            text,
        )
    )


def audit(b, base, out):
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    old = keyed(base / "output/duration-positions.csv", "view", "name")
    pairs = keyed(base / "output/pairs.csv", "name")
    summaries = defaultdict(Counter)
    details = []
    for view, root in (("original", b / "data"), ("corrected-v1", base / "corrected")):
        targets = {}
        for r in csv_rows(out / "decisions.csv"):
            name, method, arm = r["name"], r["method"], r["arm"]
            if name not in targets:
                scope, num = name.rsplit("-", 1)
                rubric = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                target = broader(rubric)
                if days(rubric) is not None:
                    assert days(rubric) == target
                targets[name] = target
            target = targets[name]
            c = summaries[view, method, arm]
            c["panel"] += 1
            if target is None:
                continue
            c["labels"] += 1
            earlier = old[view, name]
            c["new_labels"] += not earlier["target_days"]
            c["raw_available"] += bool(earlier[arm])
            c["raw_correct"] += earlier[arm] == str(target)
            if r["elapsed"]:
                assert earlier[arm] == r["elapsed"]
                paired = pairs.get((name,), {}).get(arm) == "1"
                match = r["elapsed"] == str(target)
                c["issued"] += 1
                c["equal"] += match
                c["supported"] += paired and match
                details.append(
                    {
                        "view": view,
                        "name": name,
                        "arm": arm,
                        "method": method,
                        "elapsed": r["elapsed"],
                        "target": target,
                        "both_sources_dates": int(paired),
                    }
                )
    save(
        out / "sensitivity.csv",
        [
            {
                "view": v,
                "method": m,
                "arm": a,
                **{
                    k: c[k]
                    for k in (
                        "panel",
                        "labels",
                        "new_labels",
                        "raw_available",
                        "raw_correct",
                        "issued",
                        "equal",
                        "supported",
                    )
                },
            }
            for (v, m, a), c in summaries.items()
        ],
    )
    if details:
        save(out / "intervals.csv", details)
    else:
        (out / "intervals.csv").write_text(
            "view,name,arm,method,elapsed,target,both_sources_dates\n"
        )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
