"""Paired diagnostic after freezing the packets, using the original ordered test."""

import sys
from pathlib import Path

from clauses import csv_rows
from grade_gaps import metrics
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records

from reopen import ARMS


def score(s, notes, out):
    verify(notes, out, "seal.csv", "path-admission/reopen")
    last = None
    detail = []
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            data = load(out / "pack" / (scope + ".json"))
            last = scope
        for arm in ("prior", "direct", *ARMS):
            view = unpack(bank, data[name][arm])[2]
            cited = {k for g in groups for option in g for k in option}
            view = {k: view[k] for k in cited & view.keys()}
            counts = metrics(groups, ref, view)
            detail.append(
                {
                    "name": name,
                    "method": arm,
                    "n": len(ref),
                    **counts,
                    "complete": int(counts["order"] == len(ref)),
                }
            )
    save(out / "details.csv", detail)
    comparisons = []
    for base in ("prior", "direct", "question", "visible", "flat"):
        for metric in ("strict", "order", "complete"):

            def vals(method, field=metric):
                return {
                    r["name"]: r[field] / (1 if field == "complete" else r["n"])
                    for r in detail
                    if r["method"] == method
                }

            x, y = vals(base), vals("Pair")
            assert len(x) == 200 and x.keys() == y.keys()
            comparisons.append(
                {"base": base, "metric": metric, **paired({k: (x[k], y[k]) for k in x})}
            )
    save(out / "comparisons.csv", comparisons)


def check(out):
    rows = csv_rows(out / "details.csv")
    for r in csv_rows(out / "ordering-summary.csv"):
        part = [x for x in rows if x["method"] == r["method"]]
        if r["method"] in ("linked", "source"):
            continue
        assert len(part) == 200
        for a, b in (
            ("strict", "strict"),
            ("order", "chronological"),
            ("complete", "complete_chronological"),
        ):
            assert sum(int(x[a]) for x in part) == int(r[b])


if __name__ == "__main__":
    {"score": score, "check": check}[sys.argv[1]](*map(Path, sys.argv[2:]))
