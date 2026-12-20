"""Post-score inspection only. No retrieval or use of raw conversations."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save


def changes(out):
    paths = {r["name"]: r for r in csv_rows(out / "paths.csv")}
    rows = []
    for table, metric in (("ordering", "strict"), ("bound-detail", "found")):
        records = {
            (r["name"], r["method"]): r
            for r in csv_rows(out / (table + ".csv"))
            if r.get("version", "original") == "original"
        }
        for (case, method), new in records.items():
            if method != "Pair":
                continue
            old = records[case, "similar"]
            if old[metric] == new[metric]:
                continue
            counts = paths[case]
            rows.append(
                {
                    "name": case,
                    "metric": metric,
                    "targets": new["targets"],
                    "similar": old[metric],
                    "Pair": new[metric],
                    **{
                        k: counts[k]
                        for k in (
                            "offers",
                            "similar_used",
                            "Pair_used",
                            "similar_chars",
                            "Pair_chars",
                            "similar_separated",
                            "Pair_separated",
                        )
                    },
                }
            )
    save(out / "diagnostic.csv", rows)


if __name__ == "__main__":
    changes(Path(sys.argv[1]))
