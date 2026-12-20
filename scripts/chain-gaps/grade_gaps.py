"""Post-seal only. Separate evidence missing from the layout from scorer limits."""

import sys
from pathlib import Path

from clauses import csv_rows
from intact_score import paired
from joint_assignment_citations import measure
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from score_bridge import coverage
from score_space import grade
from sequence_score import chronology
from timeline_axes import keywords

from gaps import MODES


def compare(out, aligned, methods, fields):
    evidence = {(r["name"], r["method"]): r for r in csv_rows(out / "evidence.csv")}
    counts = csv_rows(out / "paths.csv")
    summary = []
    for scope in ("all", "ordering"):
        subset = [
            r for r in counts if scope == "all" or (r["name"], "prior") in aligned
        ]
        assert len(subset) == (2000 if scope == "all" else 200)
        for m in methods:

            def change(r, field, m=m):
                k = r["name"]
                return int(evidence[k, m][field]) - int(evidence[k, "prior"][field])

            summary.append(
                {
                    "scope": scope,
                    "method": m,
                    "questions": len(subset),
                    "links": sum(int(r["pairs"]) for r in subset),
                    "empty": sum(int(r["pairs"]) == 0 for r in subset),
                    "ranked": sum(
                        int(r["plain" if m.startswith("flat") else "guided"])
                        for r in subset
                    ),
                    "different": sum(int(r["different"]) for r in subset),
                    "max_chars": max(int(r[m + "_chars"]) for r in subset),
                    **{f: sum(int(r[m + "_" + f]) for r in subset) for f in fields},
                    "more_citations": sum(max(change(r, "present"), 0) for r in subset),
                    "fewer_citations": sum(
                        max(-change(r, "present"), 0) for r in subset
                    ),
                }
            )
    save(out / "allocation.csv", summary)


def metrics(groups, ref, view):
    lookup = {k: [keywords(row[2]) for row in rs] for k, rs in view.items()}
    return {
        "strict": measure(groups, ref, lookup, True)[1],
        "order": chronology(groups, ref, view)[0],
    }


def diagnose(s, out, extra=None):
    previous = None
    results = []
    methods = ("prior", *MODES) if extra is None else ("prior", "direct", *extra)
    strict = {
        (r["name"], r["method"]): int(r["strict"])
        for r in csv_rows(out / "ordering.csv")
    }
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if scope != previous:
            data = load(out / "pack" / (scope + ".json"))
            previous = scope
        cited = {k for g in groups for opt in g for k in opt}
        everything = {k: bank[k] for k in cited}
        for m in (*methods, "allCited"):
            if m == "allCited":
                views = [("full", everything)]
            else:
                view = unpack(bank, data[name][m])[2]
                visible = {k: view[k] for k in cited & view.keys()}
                views = [
                    ("shown", visible),
                    ("reopened", {k: bank[k] for k in visible}),
                ]
            for stage, rows in views:
                scores = metrics(groups, ref, rows)
                if stage == "shown":
                    assert scores["strict"] == strict[name, m]
                results.append(
                    {
                        "name": name,
                        "method": m,
                        "stage": stage,
                        "targets": len(ref),
                        **scores,
                    }
                )
    save(out / "question-order.csv", results)
    tables = {}
    summary = []
    for m in (*methods, "allCited"):
        for stage in ("full",) if m == "allCited" else ("shown", "reopened"):
            subset = {
                r["name"]: r
                for r in results
                if r["method"] == m and r["stage"] == stage
            }
            assert len(subset) == 200
            tables[m, stage] = subset
            summary.append(
                {
                    "method": m,
                    "stage": stage,
                    **{
                        f: sum(r[f] for r in subset.values())
                        for f in ("targets", "strict", "order")
                    },
                    **{
                        "complete_" + f: sum(
                            r[f] == r["targets"] for r in subset.values()
                        )
                        for f in ("strict", "order")
                    },
                }
            )
    save(out / "ceiling.csv", summary)
    for r in csv_rows(out / "ordering-summary.csv"):
        if r["method"] in methods:
            z = next(
                x
                for x in summary
                if x["method"] == r["method"] and x["stage"] == "shown"
            )
            assert (int(r["chronological"]), int(r["complete_chronological"])) == (
                z["order"],
                z["complete_order"],
            )
    comparisons = []
    pairs = (
        ("prior", "Pair"),
        ("direct", "Pair"),
        ("flat", "Pair"),
        ("flatDirect", "flat"),
        ("flatDirect", "direct"),
        ("prior", "direct"),
    )
    if extra is not None:
        pairs = (
            ("prior", "keepPool"),
            ("prior", "keepShare"),
            ("prior", "pool"),
            ("prior", "Pair"),
            ("pool", "Pair"),
            ("flat", "Pair"),
            ("flatPool", "pool"),
            ("keepShare", "Pair"),
            ("keepPool", "pool"),
        )
    for base, m in pairs:
        for metric in ("order", "strict", "complete_order"):

            def value(r, metric=metric):
                return (
                    int(r["order"] == r["targets"])
                    if metric == "complete_order"
                    else r[metric] / r["targets"]
                )

            scores = {
                k: (value(v), value(tables[m, "shown"][k]))
                for k, v in tables[base, "shown"].items()
            }
            comparisons.append(
                {"base": base, "method": m, "metric": metric, **paired(scores)}
            )
    save(out / "comparison.csv", comparisons)


def run(s, notes, budget, out):
    controls = {"linked": "linked", "source": "source", "prior": "Pair"}
    grade(
        s,
        notes,
        budget,
        out,
        "chain-gaps",
        (*controls, *MODES),
        controls,
        "next-question",
        ("spans", "reports", "intact"),
        report=compare,
        unpack_view=unpack,
    )
    coverage(out, ("prior", *MODES))
    diagnose(s, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
