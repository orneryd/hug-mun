"""Exploratory scoring-only controls with unrestricted access to cited evidence."""

import sys
from collections import defaultdict
from pathlib import Path

from identity_slots_dates import verify
from inventory_score import records
from measure import save
from reader import load
from repeat import unpack
from sequence_score import chronology


def run(s, notes, out):
    verify(notes, out, "seal.csv", "literal-evidence")
    totals = defaultdict(list)
    for name, cat, width, status, refs, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or cat != "event_ordering":
            continue
        scope = name.rsplit("-", 1)[0]
        pages = load(out / "pack" / (scope + ".json"))[name]
        # Give the diagnostic every segment of a represented turn for free.
        for m in ("prior", "Pair"):
            _, _, view = unpack(bank, pages[m])
            for tag, v in [(m, view), (m + "_expanded", {k: bank[k] for k in view})]:
                totals[tag].append((*chronology(groups, ref, v), len(ref)))
        totals["all_segments"].append((*chronology(groups, ref, bank), len(ref)))
        cited = {k for g in groups for opt in g for k in opt} & bank.keys()
        for window in (2, 3):
            windows = {
                k: [
                    (0, 0, " ".join(x[2] for x in bank[k][j : j + window]))
                    for j in range(len(bank[k]))
                ]
                for k in cited
            }
            totals[f"adjacent_{window}"].append(
                (*chronology(groups, ref, windows), len(ref))
            )
        merged = {k: [(0, 0, " ".join(x[2] for x in bank[k]))] for k in cited}
        totals["merged_turns"].append((*chronology(groups, ref, merged), len(ref)))
    rows = []
    for m, v in totals.items():
        assert len(v) == 200 and sum(n for i, j, n in v) == 1536
        rows.append(
            {
                "layout": m,
                "ordered": sum(i for i, j, n in v),
                "any_order": sum(j for i, j, n in v),
                "complete": sum(i == n for i, j, n in v),
                "complete_any": sum(j == n for i, j, n in v),
            }
        )
    save(out / "limits.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
