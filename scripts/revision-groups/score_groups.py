"""Grade both rubric views after checksums are locked, with paired controls."""

import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save
from repeat import unpack
from score_bridge import coverage, packet_metrics
from score_space import grade

from pages import ARMS


def report(out, aligned, methods, fields):
    names = packet_metrics(out, aligned, methods, fields)
    assert not any(int(r["lost_support"]) for r in csv_rows(out / "allocation.csv"))
    rows = csv_rows(out / "runs.csv")
    totals = []
    for policy in ("open", "group"):
        for subset in ("all", "order"):
            part = [
                r
                for r in rows
                if r["policy"] == policy and (subset == "all" or r["name"] in names)
            ]
            totals.append(
                {
                    "policy": policy,
                    "subset": subset,
                    "count": len(part),
                    "searched": sum(int(r["pairs"]) > 0 for r in part),
                    **{
                        k: sum(int(r[k]) for r in part)
                        for k in (
                            "pairs",
                            "same",
                            "joint",
                            "flat",
                            "both",
                            "one",
                            "promoted",
                        )
                    },
                }
            )
    save(out / "search.csv", totals)


def run(s, notes, base, out):
    verify(notes, out, "winners.csv", "revision-groups")
    grade(
        s,
        notes,
        base,
        out,
        "revision-groups",
        ("linked", "source", "outside", *ARMS),
        {"linked": "linked", "source": "source", "outside": "single"},
        "report-bridge/repeat",
        ("used", "outside"),
        report=report,
        unpack_view=unpack,
    )
    coverage(out, ("outside", *ARMS))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
