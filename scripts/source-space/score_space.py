"""Grade only sealed layouts. Report gains and losses against the same winners."""

import sys
from pathlib import Path

from clauses import csv_rows
from grade_measures import Bound, usage, value_totals
from identity_slots_dates import verify
from intact_score import paired
from inventory_score import measure_packets
from joint_assignment_citations import measure
from measure import save, sha
from role_match_score import rotated_references
from score_fields import summarize
from sequence_score import chronology
from timeline_axes import keywords

from fit import ARMS
from reading import unpack_page


def before(m):
    return "Flat" if m.endswith("First") else "source"


def compare(out, aligned, methods, fields):
    usage(out)
    changes = []
    summary = []
    for version in ("original", "corrected"):
        rows = [
            r for r in csv_rows(out / "bound-detail.csv") if r["version"] == version
        ]
        for m in methods:

            def get(method, rows=rows):
                return {
                    r["name"]: (int(r["found"]), int(r["targets"]))
                    for r in rows
                    if r["method"] == method
                }

            base, test = get(before(m)), get(m)
            assert base.keys() == test.keys()
            data = {}
            for name, (old, n) in base.items():
                new, targets = test[name]
                assert targets == n
                data[name] = (int(old == n), int(new == n))
                if new != old:
                    changes.append(
                        {
                            "version": version,
                            "method": m,
                            "name": name,
                            "before": old,
                            "after": new,
                            "targets": n,
                        }
                    )
            summary.append(
                {"version": version, "method": m, "control": before(m), **paired(data)}
            )
    save(out / "paired-sets.csv", summary)
    if changes:
        save(out / "value-deltas.csv", changes)
    rows = csv_rows(out / "ordering.csv")
    costs = csv_rows(out / "paths.csv")
    evidence = csv_rows(out / "evidence.csv")
    metrics = []
    for m in methods:
        old = before(m)

        def index(method):
            return {r["name"]: int(r["strict"]) for r in rows if r["method"] == method}

        control, test = index(old), index(m)
        assert len(control) == len(test) == 200

        def reports(method):
            return {
                r["name"]: (int(r["present"]), int(r["full"]))
                for r in evidence
                if r["method"] == method
            }

        a, b = reports(old), reports(m)
        assert len(a) == len(b) == 2000 and all(
            a[k][0] == b[k][0] and a[k][1] <= b[k][1] for k in a
        )
        sums = {key: sum(int(r[m + "_" + key]) for r in costs) for key in fields}
        metrics.append(
            {
                "method": m,
                **sums,
                "max_chars": max(int(r[m + "_chars"]) for r in costs),
                "changed_questions": sum(int(r[m + "_used"]) > 0 for r in costs),
                "more_ordered_items": sum(max(0, test[k] - control[k]) for k in test),
                "fewer_ordered_items": sum(max(0, control[k] - test[k]) for k in test),
                "lost_item_support": sum(
                    len(aligned[k, old] - aligned[k, m]) for k in test
                ),
                "additional_whole": sum(b[k][1] - a[k][1] for k in a),
            }
        )
    save(out / "allocation.csv", metrics)


def grade(
    s,
    notes,
    previous,
    out,
    study,
    arms,
    controls,
    reference,
    fields,
    *,
    report=compare,
    unpack_view=unpack_page,
):
    verify(notes, out, "seal.csv", study)
    verify(notes, out, "inventory.csv", "measure-paths")
    base = s / "event-spans-v1"
    packets = s / "selective-open-v1/trial"
    assert (
        sha(previous / "evidence.csv")
        == "b7f194ed22c100b5fdfb0461e1cd1005e2a4b838e87e0b7a3ce39f377c4daf17"
    )

    def old(path):
        return {r["name"]: r for r in csv_rows(path) if r["method"] == "linked"}

    seq = {}
    aligned = {}

    def observe(name, m, view, groups, ref):
        seq[name, m] = (chronology(groups, ref, view)[0], len(ref))
        cited = {k for g in groups for option in g for k in option}
        lookup = {k: [keywords(x[2]) for x in view[k]] for k in cited & view.keys()}
        aligned[name, m] = {
            i for i, item in enumerate(ref) if measure(groups, [item], lookup, True)[1]
        }

    content = Bound(s, base, packets, out)
    measure_packets(
        s,
        base,
        packets,
        out,
        content,
        rotated_references(s),
        arms,
        old(notes / "event-budget/ordering.csv"),
        old(previous / "evidence.csv"),
        "linked",
        ("linked",),
        (),
        inspect=observe,
        unpack_page=unpack_view,
    )
    summarize(out, content.details, seq, arms)
    value_totals(out, content, arms)
    for file in ("numeric.csv", "bound.csv", "ordering-summary.csv", "suite.csv"):
        prior = csv_rows(notes / reference / file)
        for row in csv_rows(out / file):
            if row["method"] in controls:
                row["method"] = controls[row["method"]]
                assert row in prior
    report(out, aligned, arms[len(controls) :], fields)


def run(s, notes, previous, out):
    extra = out.name == "extra"
    study = "source-space/extra" if extra else "source-space"
    controls = (
        {"linked": "linked", "source": "both"}
        if extra
        else {"linked": "linked", "source": "Pair", "Flat": "Flat"}
    )
    arms = ("linked", "source", "reverse", "shortest", "Pair") if extra else ARMS
    grade(
        s,
        notes,
        previous,
        out,
        study,
        arms,
        controls,
        "source-space" if extra else "measure-paths",
        ("offered", "used", "saved", "trimmed", "label_saving"),
    )
    if extra:
        key = {
            r["id"]: int(r["index"])
            for r in csv_rows(notes / "missing-fields/fragments.csv")
        }
        summary = []
        for stage in ("arrival", "final"):
            rows = [r for r in csv_rows(out / "vehicles.csv") if r["stage"] == stage]
            assert len(rows) == 18 and set(key) == {r["report"] for r in rows}
            hidden = [r for r in rows if key[r["report"]] > 0]
            summary.append(
                {
                    "stage": stage,
                    "reports": len(rows),
                    "paths": sum(int(r["paths"]) for r in rows),
                    "hidden": len(hidden),
                    "found": sum(
                        int(r["destination"]) == key[r["report"]] for r in hidden
                    ),
                    "wrong": sum(
                        0 <= int(r["destination"]) != key[r["report"]] for r in rows
                    ),
                    "max_chars": max(int(r["chars"]) for r in rows),
                }
            )
        save(out / "fragments.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
