"""Scoring-only decomposition of the old event wording gaps."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from joint_assignment_citations import measure
from measure import save
from packet import checks, prior
from prewrite import encode
from role_match_score import records
from timeline_axes import keywords


def diagnose(s, notes, out):
    old = {
        r["name"]: int(r["strict"])
        for r in csv_rows(notes / "temporal-intact/ordering.csv")
        if r["method"] == "both_pages"
    }
    _, packs = checks(notes)
    last = None
    totals = defaultdict(Counter)
    for name, cat, n, status, refs, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if n != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            pages = prior(s, scope, packs)
            last = scope
        rows = pages[name]["both_pages"]
        _, view = encode(bank, rows)
        cited = {k for group in groups for opt in group for k in opt}
        full = {k: [keywords(r[2]) for r in bank[k]] for k in cited}
        shown = {k: [keywords(r[2]) for r in view[k]] for k in cited & view.keys()}
        ds = [
            measure(groups, ref, lookup, True)[1]
            for lookup in (shown, {k: full[k] for k in shown}, full)
        ]
        assert ds[0] == old.pop(name) and ds == sorted(ds)
        for label in (scope.split("-")[0], "all"):
            totals[label].update(
                questions=1,
                events=len(ref),
                shown=ds[0],
                reopened=ds[1],
                unlimited=ds[2],
                reports=len(view),
                spans=len(rows),
                valid=int(status == "valid"),
                cited=len(refs),
                missing=len(refs - view.keys()),
                all_sources=int(status == "valid" and refs <= view.keys()),
            )
    assert not old
    save(
        out / "diagnosis.csv", [dict(length=k, **v) for k, v in sorted(totals.items())]
    )


if __name__ == "__main__":
    diagnose(*map(Path, sys.argv[1:]))
