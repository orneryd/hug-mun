"""Post-selection BEAM diagnostic, using labeled evidence only during evaluation."""

import sys
from itertools import pairwise
from pathlib import Path

from clauses import csv_rows
from joint_assignment_citations import measure
from measure import save
from role_match_score import records, rotated_references
from timeline_axes import keywords


def run(s, base, packets, out):
    controls = rotated_references(s)
    observed = {
        r["name"]: int(r["strict"])
        for r in csv_rows(out / "ordering.csv")
        if r["method"] == "opening"
    }
    full = {
        r["name"]: int(r["strict"])
        for r in csv_rows(out / "ceilings.csv")
        if r["method"] == "opening"
    }
    rows = []
    for name, _, width, _, _, bank, _, groups, ref in records(s, base, packets):
        if width != 192 or groups is None:
            continue
        cited = {k for group in groups for option in group for k in option}
        spans = {k: [keywords(x[2]) for x in bank[k]] for k in bank.keys() & cited}
        neighbors = {
            k: ws + [a | b for a, b in pairwise(ws)] for k, ws in spans.items()
        }
        whole = {k: [set().union(*ws)] for k, ws in spans.items()}
        row = {
            "name": name,
            "targets": len(ref),
            "visible": observed.pop(name),
            "selected_full": full.pop(name),
        }
        for method, view in (
            ("all", spans),
            ("adjacent", neighbors),
            ("report", whole),
        ):
            row[method] = measure(groups, ref, view, True)[1]
            row[method + "_control"] = measure(groups, controls[name], view, True)[1]
        assert (
            row["visible"]
            <= row["selected_full"]
            <= row["all"]
            <= row["adjacent"]
            <= row["report"]
            <= row["targets"]
        )
        rows.append(row)
    assert len(rows) == 200 and not observed and not full
    save(out / "diagnosis.csv", rows)
    print({key: sum(row[key] for row in rows) for key in rows[0] if key != "name"})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
