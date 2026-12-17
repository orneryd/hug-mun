"""Describe paired transitions and agreement. Disagreements are a selected sample."""

import json
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows


def compare(rows):
    changes = Counter((r["alone_link"], r["context_link"]) for r in rows)
    return {
        "pairs": len(rows),
        "depth": dict(sorted(Counter(int(r["depth"]) for r in rows).items())),
        "no_subject": sum(r["topic_present"] == "0" for r in rows),
        "choices": {
            field: dict(sorted(Counter(r[field] for r in rows).items()))
            for field in (
                "batch",
                "batch_link",
                "rule",
                "alone",
                "alone_link",
                "context",
                "context_link",
            )
        },
        "raw_delta": sum(r["alone"] != r["context"] for r in rows),
        "admitted_delta": sum(v for (a, b), v in changes.items() if a != b),
        "transitions": {f"{a}->{b}": v for (a, b), v in sorted(changes.items())},
        "tokens": {
            arm: sum(int(r[arm + "_tokens"]) for r in rows)
            for arm in ("alone", "context")
        },
    }


def agreement(sample):
    return {
        "n": len(sample),
        **{
            key: sum(x[key] == x["expected"] for x in sample)
            for key in ("alone", "context", "alone_link", "context_link", "rule")
        },
    }


def run(out):
    rows = csv_rows(out / "links.csv")
    controls = csv_rows(out / "controls.csv")
    sample = csv_rows(out / "review.csv")
    diffs = sorted(
        [x for x in rows if x["alone"] != x["context"]], key=lambda r: r["id"]
    )[:24]
    assert [r["id"] for r in diffs] == [r["id"] for r in sample]
    reviewed = [
        {**p, **r} for p, r in zip(diffs, sample, strict=True) if r["expected"] != "?"
    ]
    valid = [r for r in rows if int(r["depth"])]
    stats = {
        "all": compare(rows),
        "with_context": compare(valid),
        "controls": agreement(controls),
        "contrast_controls": agreement(
            [r for r in controls if r["condition"] == "contrast"]
        ),
        "changed_review": agreement(reviewed),
        "unclear": len(sample) - len(reviewed),
        "graphs_changed": sum(
            r["context_graph"] != r["alone_graph"] for r in csv_rows(out / "stores.csv")
        ),
    }
    (out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
