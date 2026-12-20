"""Summarize independent graph checks. A search block may contain ten pairs."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save, sha


def summarize(out):
    assert sha(out / "seal.csv") == sha(out / "verified/seal.csv")
    for row in csv_rows(out / "seal.csv"):
        for folder in (out, out / "verified"):
            assert sha(folder / row["file"]) == row["sha256"]
    beam = list(csv_rows(out / "verified/graph/hops.csv"))
    police = list(csv_rows(out / "anchor/hops.csv"))
    groups = [("BEAM", beam, csv_rows(out / "usage.csv")[0])]
    for item in csv_rows(out / "fragments.csv"):
        if item["method"] != "Pair":
            continue
        count = int(item["groups"])
        groups.append((item["stage"], police[:count], item))
        police = police[count:]
    assert not police
    results = []
    for name, rows, summary in groups:
        assert len(rows) == int(summary["groups"])

        def total(k, rows=rows):
            return sum(int(r[k]) for r in rows)

        assert total("guided") == int(summary["Pair" if name == "BEAM" else "paths"])
        if name == "BEAM":
            assert total("expanded") == int(summary["Flat"])
        results.append(
            {
                "scope": name,
                "blocks": len(rows),
                "guided": total("guided"),
                "expanded": total("expanded"),
                "both_ranked": total("both_ranked"),
                "mate_unranked": total("expanded") - total("both_ranked"),
                "incoming": total("incoming"),
            }
        )
    save(out / "hops.csv", results)


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
