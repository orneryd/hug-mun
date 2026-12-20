"""Scoring-only study of statement boundaries and source group capacity."""

import sys
from collections import Counter
from pathlib import Path

from joint_assignment_citations import measure
from measure import save
from role_match_score import records, rotated_references
from timeline_axes import keywords


def limits(s, out):
    rotated = rotated_references(s)
    totals = Counter()
    detail = []
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        cited = sorted({k for group in groups for option in group for k in option})
        single = {k: [keywords(x[2]) for x in bank[k]] for k in cited}
        neighboring = {
            k: [
                value | parts[min(i + 1, len(parts) - 1)]
                for i, value in enumerate(parts)
            ]
            for k, parts in single.items()
        }
        all_terms = {k: [set().union(*parts)] for k, parts in single.items()}
        sources = [[[k]] for k in cited]
        row = {
            "events": len(ref),
            "capacity": min(len(ref), sum(any(g) for g in groups)),
        }
        for title, index, parts in [
            ("single", groups, single),
            ("neighbor", groups, neighboring),
            ("report", groups, all_terms),
            ("ungrouped", sources, all_terms),
        ]:
            row[title] = measure(index, ref, parts, True)[1]
            row[title + "_rotated"] = measure(index, rotated[name], parts, True)[1]
        assert row["single"] <= row["neighbor"] <= row["report"] <= row["capacity"]
        totals.update(row)
        detail.append({"name": name, **row})
    assert len(detail) == 200 and totals["single"] == 1230
    save(out / "boundaries.csv", detail)
    save(out / "limits.csv", [dict(totals)])


if __name__ == "__main__":
    limits(*map(Path, sys.argv[1:]))
