"""Independent grading after layout and path locks."""

import sys
from pathlib import Path

from clauses import csv_rows
from grade_blend import compare
from grade_gaps import metrics
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from score_bridge import coverage
from score_space import grade

from protect import ARMS, CONTROLS, EXTRA


def score(s, notes, budget, out):
    extra = out.name in ("minimal", "retry")
    arms = EXTRA if extra else ARMS

    def summarize(out, aligned, methods, fields):
        compare(out, aligned, ("prior", *methods), fields)

    grade(
        s,
        notes,
        budget,
        out,
        "preserve-paths/" + out.name if extra else "preserve-paths",
        (*CONTROLS, "second", *arms),
        {k: k for k in CONTROLS},
        "chain-gaps",
        (
            "routed",
            "fallback",
            "events",
            "kept",
            "sole",
            "sole_lost",
            "joint",
            "ordinary",
            "added",
            "removed",
            *(("relaxed",) if extra else ()),
        ),
        report=summarize,
        unpack_view=unpack,
    )
    coverage(out, ("prior", "direct", "second", *arms))
    for filename in ("ordering-summary", "suite", "bound", "coverage"):
        expected = [
            r
            for r in csv_rows(notes / "path-admission/reopen" / (filename + ".csv"))
            if r["method"] == "Pair"
        ]
        assert expected and expected == [
            r | {"method": "Pair"}
            for r in csv_rows(out / (filename + ".csv"))
            if r["method"] == "second"
        ]


def details(s, notes, out):
    verify(
        notes,
        out,
        "seal.csv",
        "preserve-paths/" + out.name
        if out.name in ("minimal", "retry")
        else "preserve-paths",
    )
    last = None
    rows = []
    arms = EXTRA if out.name in ("minimal", "retry") else ARMS
    methods = ("prior", "second", "direct", *arms)
    for name, _, width, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or groups is None:
            continue
        scope = name.rsplit("-", 1)[0]
        if last != scope:
            data = load(out / "pack" / (scope + ".json"))
            last = scope
        for arm in methods:
            view = unpack(bank, data[name][arm])[2]
            cited = {k for g in groups for option in g for k in option}
            hit = metrics(groups, ref, {k: view[k] for k in cited & view.keys()})
            rows.append(
                {
                    "name": name,
                    "method": arm,
                    "n": len(ref),
                    **hit,
                    "complete": int(hit["order"] == len(ref)),
                }
            )
    assert len(rows) == len(methods) * 200
    save(out / "timelines.csv", rows)
    comparisons = []
    for before, after in [
        *((m, "Pair") for m in methods if m != "Pair"),
        *(
            (("frozen", "narrow"),)
            if out.name in ("minimal", "retry")
            else (("independent", "event"),)
        ),
    ]:
        for col in ("strict", "order", "complete"):

            def vals(m, field=col):
                return {
                    r["name"]: r[field] / (1 if field == "complete" else r["n"])
                    for r in rows
                    if r["method"] == m
                }

            a, b = vals(before), vals(after)
            assert len(a) == 200 and a.keys() == b.keys()
            comparisons.append(
                {
                    "before": before,
                    "after": after,
                    "metric": col,
                    **paired({k: (a[k], b[k]) for k in a}),
                }
            )
    save(out / "comparisons.csv", comparisons)


def check(out):
    rows = csv_rows(out / "timelines.csv")
    for r in csv_rows(out / "ordering-summary.csv"):
        if r["method"] in ("linked", "source"):
            continue
        part = [x for x in rows if x["method"] == r["method"]]
        assert len(part) == 200
        for a, b in (
            ("strict", "strict"),
            ("order", "chronological"),
            ("complete", "complete_chronological"),
        ):
            assert sum(int(x[a]) for x in part) == int(r[b])
    values = csv_rows(out / "bound-detail.csv")
    changes = []
    for version in ("original", "corrected"):
        for category in sorted({r["category"] for r in values} | {"all"}):
            for metric in ("found", "near", "clear"):

                def aggregate(m, field=metric, v=version, c=category):
                    return {
                        r["name"]: int(r[field])
                        for r in values
                        if r["method"] == m
                        and r["version"] == v
                        and (c == "all" or r["category"] == c)
                    }

                a, b = aggregate("prior"), aggregate("Pair")
                assert a.keys() == b.keys()
                changes.append(
                    {
                        "version": version,
                        "category": category,
                        "metric": metric,
                        "n": len(a),
                        "before": sum(a.values()),
                        "after": sum(b.values()),
                        "gains": sum(max(0, b[k] - a[k]) for k in a),
                        "losses": sum(max(0, a[k] - b[k]) for k in a),
                    }
                )
    save(out / "quantities.csv", changes)


if __name__ == "__main__":
    {"score": score, "details": details, "check": check}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
