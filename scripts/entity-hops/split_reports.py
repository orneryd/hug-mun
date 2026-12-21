"""Retain uncertain identity/time alternatives alongside agreement."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save

from reports import sign, table


def clock_cue(text):
    if re.search(r"\b\d{1,2}:[0-5]\d\b", text):
        return "clock"
    if re.search(
        r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten) minutes? (?:ago|back)\b",
        text,
        re.IGNORECASE,
    ):
        return "relative"
    return "unbound"


def partition(row, clocks):
    a = row["source"]
    result = {"conditional": [], "open": [], "no_clock": []}
    for b, entry in row["options"].items():
        both = entry["possible"]
        sure = entry["necessary"]
        assert set(sure) <= set(both)
        if "unbound" in (clocks[a], clocks[b]):
            result["no_clock"].append([b, both])
        else:
            for d in both:
                result["conditional" if d in sure else "open"].append([b, d])
    return dict(source=a, stage=row["stage"], **result, decision=None)


def run(root, notes):
    clocks = {k: clock_cue(v["text"]) for k, v in table(notes / "reports.csv").items()}
    result = [
        partition(row, clocks)
        for row in json.loads((root / "directed.json").read_text())
    ]
    (root / "partition.json").write_text(json.dumps(result, sort_keys=True))
    key = table(notes / "routes-key.csv")
    counts = defaultdict(Counter)
    for r in result:
        a = key[r["source"]]
        c = counts[r["stage"]]
        c.update(
            requests=1,
            undated=len(r["no_clock"]),
            undated_candidates=sum(bool(x[1]) for x in r["no_clock"]),
        )
        for b, _ in r["no_clock"]:
            assert min(int(key[b]["minute"]), int(a["minute"])) < 0
        for name in ("conditional", "open"):
            for b, d in r[name]:
                x = key[b]
                assert min(int(a["minute"]), int(x["minute"])) >= 0
                hit = a["entity"] == x["entity"] and d == sign(
                    int(x["minute"]) - int(a["minute"])
                )
                c[name + ("_match" if hit else "_extra")] += 1
    save(
        root / "partition.csv",
        [
            dict(
                stage=stage,
                **{
                    name: v[name]
                    for name in (
                        "requests",
                        "conditional_match",
                        "conditional_extra",
                        "open_match",
                        "open_extra",
                        "undated",
                        "undated_candidates",
                    )
                },
            )
            for stage, v in counts.items()
        ],
    )


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement",
    )
