"""After the lock, locate missing support under a set of relaxed reading limits."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment_citations import measure
from measure import save
from reader import load
from reading import unpack_page
from role_match_score import records
from timeline_axes import keywords


def run(s, notes, out):
    for name in ("winners.csv", "seal.csv"):
        verify(notes, out, name, "report-bridge")
    old = {r["name"]: r for r in csv_rows(notes / "action-index/upper-detail.csv")}
    counts = Counter()
    complete = Counter()
    details = []
    last = None
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != last:
            pages = load(out / "pack" / (scope + ".json"))
            paths = load(out / "paths" / (scope + ".json"))
            last = scope
        shown = unpack_page(bank, pages[name]["source"])[2]
        cited = {k for g in groups for opt in g for k in opt}
        available = {k: [keywords(x[2]) for x in bank[k]] for k in cited}

        def hit(view, groups=groups, ref=ref):
            return measure(groups, ref, view, True)[1]

        delivered = {
            k: [keywords(x[2]) for x in shown[k]] for k in cited & shown.keys()
        }
        reached = {k: available[k] for k in delivered}
        prior = old.pop(name)
        row = {
            "delivered": hit(delivered),
            "reached": hit(reached),
            "all": hit(available),
        }
        assert (row["delivered"], row["reached"], row["all"]) == tuple(
            int(prior[k]) for k in ("delivered", "reached", "all_cited")
        )
        for m, item in paths[name].items():
            offered = {
                k: [available[k][j]] for _, (k, j) in item["pairs"] if k in cited
            }
            entire = {k: available[k] for k in offered}
            assert not offered.keys() & shown.keys()
            row[m + "_statements"] = hit(delivered | offered)
            row[m + "_reports"] = hit(delivered | entire)
            row[m + "_combined"] = hit(reached | entire)
            assert (
                row["delivered"]
                <= row[m + "_statements"]
                <= row[m + "_reports"]
                <= row[m + "_combined"]
                <= row["all"]
            )
        counts.update(row)
        complete.update(k for k, v in row.items() if v == len(ref))
        details.append({"name": name, "targets": len(ref), **row})
    assert len(details) == 200 and not old
    save(
        out / "potential.csv",
        [{"view": k, "matched": n, "complete": complete[k]} for k, n in counts.items()],
    )
    save(out / "potential-detail.csv", details)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
