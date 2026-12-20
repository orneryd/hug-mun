"""Compare frozen page selections with each rubric via the existing evaluator."""

import sys
from pathlib import Path

from clauses import csv_rows
from guided_events import ARMS, PRIOR, STUDY
from identity_slots_dates import verify
from inventory_score import measure_packets
from prewrite_score import unpack
from repeated_content import Content
from role_match_score import rotated_references


def evaluate(
    s,
    notes,
    base,
    packets,
    out,
    *,
    study=STUDY,
    arms=ARMS,
    comparisons=(("observed", "neighbor"),),
):
    verify(notes, out, "seal.csv", study)

    def prior(file):
        return {
            r["name"]: r
            for r in csv_rows(notes / PRIOR / file)
            if r["method"] == arms[0]
        }

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        arms,
        prior("ordering.csv"),
        prior("evidence.csv"),
        arms[0],
        arms,
        comparisons,
        unpack_page=unpack,
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
