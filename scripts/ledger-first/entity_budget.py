"""Post hoc packet occupancy by conversation size. No change to retrieval or grading."""

import sys
from pathlib import Path
from statistics import mean

from clauses import csv_rows
from measure import save


def occupancy(work, out):
    rows = csv_rows(work / "coverage.csv")
    reference = {
        (x["key"], x["index"]): x for x in rows if x["arm"] == "isolated_combined"
    }
    results = []
    for arm in [
        "isolated_combined",
        "Hybrid_latest",
        "Hybrid_timeline",
        "Hybrid_recent",
        "Hybrid_mentions",
        "Hybrid_union",
        "Dense_mentions",
        "Lexical_mentions",
    ]:
        for split in ("all", "100K", "500K", "1M", "10M"):
            group = [
                x
                for x in rows
                if x["arm"] == arm
                and (split == "all" or x["key"].startswith(split + "-"))
            ]
            eligible = [
                x
                for x in group
                if x["task"] == "event_ordering" and x["status"] == "valid"
            ]
            delta = [
                int(x["hit"]) - int(reference[x["key"], x["index"]]["hit"])
                for x in eligible
            ]
            results.append(
                {
                    "arm": arm,
                    "split": split,
                    "questions": len(group),
                    "mean_chars": round(mean(int(x["chars"]) for x in group), 1),
                    "mean_sources": round(mean(int(x["sources"]) for x in group), 1),
                    "eligible_ordering": len(eligible),
                    "gained": sum(max(0, x) for x in delta),
                    "lost": sum(max(0, -x) for x in delta),
                    "wins": sum(x > 0 for x in delta),
                    "losses": sum(x < 0 for x in delta),
                }
            )
    save(out / "budget.csv", results)


if __name__ == "__main__":
    occupancy(*map(Path, sys.argv[1:]))
