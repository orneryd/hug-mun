"""Score discussion routing only after locking all packets."""

import sys
from pathlib import Path

from clauses import csv_rows
from guided_events_score import evaluate
from measure import save
from session_gap import ARMS, STUDY


def breakdown(out, methods=ARMS):
    rows = list(csv_rows(out / "ordering.csv"))
    routing = {r["name"]: r for r in csv_rows(out / "routing.csv")}
    ceiling = {
        (r["name"], r["method"]): int(r["strict"])
        for r in csv_rows(out / "ceilings.csv")
    }
    results = []
    for length in ("100K", "500K", "1M", "10M"):
        for method in methods:
            part = [
                r
                for r in rows
                if r["method"] == method and r["name"].startswith(length + "-")
            ]
            results.append(
                {
                    "length": length,
                    "method": method,
                    "questions": len(part),
                    "range": sum(int(routing[r["name"]]["range"]) for r in part),
                    "targets": sum(int(r["targets"]) for r in part),
                    "strict": sum(int(r["strict"]) for r in part),
                    "selected_report_ceiling": sum(
                        ceiling[r["name"], method] for r in part
                    ),
                    "all_matched": sum(r["targets"] == r["strict"] for r in part),
                }
            )
    save(out / "breakdown.csv", results)


if __name__ == "__main__":
    evaluate(
        *map(Path, sys.argv[1:]),
        study=STUDY,
        arms=ARMS,
        comparisons=(
            ("dates", "combined"),
            ("missing", "combined"),
            ("combined", "both_pages"),
        ),
    )
    breakdown(Path(sys.argv[-1]))
