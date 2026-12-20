"""Test singleton promotion and challenge each with a synthetic competing pointer."""

import csv
import sys
from pathlib import Path

from trial import trial


def run(probe, folder, model, notes):
    with (notes / "temporal-answer-spans/police/choices.csv").open() as f:
        reports = [
            {
                "id": r["stage"] + "-" + r["report"],
                "Kind": "CURRENT",
                "Value": "unconfirmed",
                "Possible": r["possible"],
                "Cut": int(r["cut"]),
                "Text": "I think this report might refer to another vehicle. I have no confirmation.",
            }
            for r in csv.DictReader(f)
            if r["updates"] == "none"
        ]
    assert len(reports) == 36
    answers = trial(probe, folder, model, False, reports)
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        gold = {
            r["id"]: r["entity"] for r in csv.DictReader(f) if r["origin"] == r["id"]
        }
    for stage in ("arrival", "final"):
        cases = {
            r["id"].split("-")[1]: r for r in answers if r["id"].startswith(stage + "-")
        }
        assert cases.keys() == gold.keys()
        for r in cases.values():
            if r["current"]:
                assert (
                    r["states"] == 1
                    and r["error"] == "CARDINALITY"
                    and r["outcome"] == "held"
                )
            else:
                assert r["states"] == 0 and r["outcome"] == "ambiguous"
        print(
            stage,
            "right",
            sum(r["current"] == gold[k] for k, r in cases.items()),
            "wrong",
            sum(
                bool(r["current"]) and r["current"] != gold[k] for k, r in cases.items()
            ),
            "withheld",
            sum(not r["current"] for r in cases.values()),
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
