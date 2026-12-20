"""Compare the two sealed runs. Never imported by either retrieval path."""

import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from intact_score import paired
from measure import save

from fields import MODES, study


def numeric(folder, m, version):
    return {
        r["name"]: int(r["matched"]) / int(r["targets"])
        for r in csv_rows(folder / "details.csv")
        if r["method"] == m and r["version"] == version
    }


def compare(notes, out):
    for folder in (out, out / "source"):
        verify(notes, folder, "seal.csv", study(folder))
    diff = []
    for v in ("original", "corrected"):
        for m in MODES:
            first = numeric(out, m, v)
            second = numeric(out / "source", m, v)
            assert len(first) == 589 and first.keys() == second.keys()
            diff.append(
                {
                    "version": v,
                    "method": m,
                    **paired({k: (a, second[k]) for k, a in first.items()}),
                }
            )
    save(out / "expansion.csv", diff)

    # Post-run manual annotation of the fictional text. Index 0 was shown.
    # Only actual revealed symbols count, not "no readable plate".
    key = {
        r["id"]: int(r["index"])
        for r in csv_rows(notes / "missing-fields/fragments.csv")
    }
    summary = []
    for mode in ("local", "source"):
        path = (out if mode == "local" else out / "source") / "vehicles.csv"
        for stage in ("arrival", "final"):
            for m in MODES:
                cases = [
                    r
                    for r in csv_rows(path)
                    if r["stage"] == stage and r["method"] == m
                ]
                assert len(cases) == 18 and {r["report"] for r in cases} == set(key)
                targets = [r for r in cases if key[r["report"]] > 0]
                summary.append(
                    {
                        "mode": mode,
                        "stage": stage,
                        "method": m,
                        "groups": sum(int(r["groups"]) for r in cases),
                        "paths": sum(int(r["paths"]) for r in cases),
                        "targets": len(targets),
                        "eligible": sum(int(r["eligible"]) for r in targets),
                        "found": sum(
                            int(r["destination"]) == key[r["report"]] for r in targets
                        ),
                        "other_own": sum(
                            int(r["own"]) and int(r["destination"]) != key[r["report"]]
                            for r in cases
                        ),
                        "max_chars": max(int(r["chars"]) for r in cases),
                    }
                )
    save(out / "fragments-read.csv", summary)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
