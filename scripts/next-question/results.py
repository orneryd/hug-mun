"""Grade only the frozen reading layouts. No queries are executed here."""

import sys
from pathlib import Path

from clauses import csv_rows
from intact_score import paired
from measure import save
from repeat import unpack
from score_bridge import coverage, packet_metrics
from score_space import grade


def compare(out, aligned, methods, fields):
    after = packet_metrics(out, aligned, methods, fields)
    rows = csv_rows(out / "ordering.csv")
    controls = []
    for ctrl in ("previous", "mixed", "similar", "plain", "flat"):
        rates = {
            r["name"]: int(r["strict"]) / int(r["targets"])
            for r in rows
            if r["method"] == ctrl
        }
        assert rates.keys() == after.keys()
        controls.append(
            {"control": ctrl, **paired({k: (v, after[k]) for k, v in rates.items()})}
        )
    save(out / "comparison.csv", controls)
    stats = csv_rows(out / "paths.csv")
    totals = []
    for subset in ("all", "ordering"):
        part = [r for r in stats if subset == "all" or r["name"] in after]
        totals.append(
            dict(
                subset=subset,
                n=len(part),
                eligible=sum(int(r["offers"]) > 0 for r in part),
                split_cases=sum(int(r["splits"]) > 0 for r in part),
                **{
                    k: sum(int(r[k]) for r in part)
                    for k in (
                        "offers",
                        "splits",
                        "joint",
                        "flat",
                        "Pair_changed_rank",
                        "similar_separated",
                        "Pair_separated",
                    )
                },
            )
        )
    save(out / "search.csv", totals)


def run(s, notes, budget, out):
    controls = {m: m for m in ("linked", "source", "previous", "mixed")}
    grade(
        s,
        notes,
        budget,
        out,
        "next-question",
        (*controls, "similar", "plain", "flat", "Pair"),
        controls,
        "clarify",
        ("used", "separated", "changed_rank"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("previous", "mixed", "similar", "plain", "flat", "Pair"))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
