"""Post hoc comparison across both stages on the same development questions."""

import sys
from pathlib import Path

from clauses import csv_rows
from intact_score import paired
from layout_reader import SPLITS
from measure import save


def run(out):
    rows = []
    comparisons = []
    for version in ("original", "corrected"):

        def scores(folder, method, version=version):
            return {
                r["name"]: (int(r["found"]), int(r["targets"]), r["category"])
                for r in csv_rows(out / folder / "bound-detail.csv")
                if r["method"] == method and r["version"] == version
            }

        baseline = scores("space", "source")
        final = scores("extra", "Pair")
        assert baseline.keys() == final.keys()
        assert all(
            old[1:] == final[k][1:] and old[0] <= final[k][0]
            for k, old in baseline.items()
        )
        pairs = {
            k: (int(a == n), int(final[k][0] == n)) for k, (a, n, _) in baseline.items()
        }
        comparisons.append({"version": version, **paired(pairs)})
        groups = sorted({r[2] for r in baseline.values()})
        for group in (*SPLITS, *groups):
            keys = [
                k
                for k, v in baseline.items()
                if k.split("-")[0] == group or v[2] == group
            ]
            rows.append(
                {
                    "version": version,
                    "group": group,
                    "questions": len(keys),
                    "before": sum(pairs[k][0] for k in keys),
                    "after": sum(pairs[k][1] for k in keys),
                    "targets": sum(baseline[k][1] for k in keys),
                    "missing": sum(final[k][1] - final[k][0] for k in keys),
                }
            )
    save(out / "subgroups.csv", rows)
    save(out / "endpoints.csv", comparisons)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
