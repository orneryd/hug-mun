"""Record parser coverage on fictional source text before linking the masked domains."""

import csv
import sys
from pathlib import Path

import en_core_web_sm

from extract import frames


def audit(source, out):
    model = en_core_web_sm.load(disable=["ner"])
    with source.open() as f:
        reports = list(csv.DictReader(f))
    assert len(reports) == 20
    with (out / "incident.csv").open("w") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(
            ["id", "received", "characters", "predicates", "both_heads", "cued"]
        )
        for r in reports:
            spans = list(frames(model(r["text"])))
            table.writerow(
                [
                    r["id"],
                    r["received"],
                    len(r["text"]),
                    len(spans),
                    sum(bool(a and b) for *_, a, b, _ in spans),
                    sum(bool(x[7]) for x in spans),
                ]
            )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
