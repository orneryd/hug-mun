"""Post-score ceilings for ordering. No search or database writes."""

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


def audit(s, notes, out):
    verify(notes, out, "seal.csv", "action-index")
    verify(notes, out, "winners.csv", "action-index")
    counts = Counter()
    complete = Counter()
    old = {
        r["name"]: int(r["strict"])
        for r in csv_rows(out / "ordering.csv")
        if r["method"] == "append"
    }
    last = None
    details = []
    for name, _, n, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            last = scope
            pages = load(out / "pack" / (scope + ".json"))
            paths = load(out / "paths" / (scope + ".json"))
        page = pages[name]["append"]
        cited = {k for g in groups for opt in g for k in opt}
        shown = unpack_page(bank, page)[2]
        visible = cited.intersection(shown)
        lookup = {k: [keywords(r[2]) for r in shown[k]] for k in visible}
        results = {}

        def step(key, lookup=lookup, results=results, groups=groups, ref=ref):
            n = measure(groups, ref, lookup, True)[1]
            assert n >= max(results.values(), default=0)
            results[key] = n
            complete[key] += int(n == len(ref))

        step("delivered")
        assert results["delivered"] == old.pop(name)
        for k, j, *_ in page["rows"]:
            if k in visible:
                lookup[k].append(keywords(bank[k][j][2]))
        step("restored")
        for k, a, b, *_ in paths[name]["pairs"]:
            if k in visible:
                lookup[k].extend(keywords(bank[k][j][2]) for j in (a, b))
        step("shortlist")
        for k in visible:
            lookup[k].extend(keywords(r[2]) for r in bank[k])
        step("reached")
        for k in cited - set(shown):
            lookup[k] = [keywords(r[2]) for r in bank[k]]
        step("all_cited")
        counts.update(results)
        details.append({"name": name, "targets": len(ref), **results})
    assert len(details) == 200 and not old
    save(
        out / "upper.csv",
        [
            {
                "view": k,
                "matched": v,
                "targets": sum(r["targets"] for r in details),
                "complete": complete[k],
                "questions": len(details),
            }
            for k, v in counts.items()
        ],
    )
    save(out / "upper-detail.csv", details)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
