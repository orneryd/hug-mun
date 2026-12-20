"""Scoring and fictional evaluation for the independent action search study."""

import sys
from pathlib import Path

from action_dials import METHODS, PRIOR, STUDY, actions, rotate, search
from clauses import csv_rows
from identity_slots_dates import verify
from inventory_gap import locate
from inventory_reports import RULES, build
from inventory_score import measure_packets
from measure import save
from repeated_content import Content
from role_match_score import report_scores, rotated_references


def report_ranks(target, terms, idf, edges, transform=None):
    parts = actions("", [x[2] for x in target])
    arrays = search(parts, terms, idf, edges)

    def ranks(queues):
        if transform:
            queues = transform(queues, terms)
        keys = list(dict.fromkeys(rotate(queues)))
        points = {k: len(keys) - i for i, k in enumerate(keys)}
        return [points.get(k, 0) for k in terms]

    return tuple(map(ranks, arrays))


def fiction(notes, base, windows, out):
    build(notes, base, windows, out, rank=report_ranks)


def evaluate(s, notes, base, packets, out, bands=False):
    if bands:
        from action_reach import graph_first
        from action_spread import METHODS as methods

        out = out / "bands"
        study = STUDY + "/bands"
        baseline = STUDY
        control = "linked"
        comparisons = (("spread", "both"), ("even", "both"))
        graph_first(notes, out, study)
    else:
        methods = METHODS
        study = STUDY
        baseline = PRIOR
        control = "expanded"
        comparisons = (("parallel", "linked"), ("linked", "reserve"))
    measure(
        s, notes, base, packets, out, study, baseline, control, methods, comparisons
    )


def measure(
    s, notes, base, packets, out, study, baseline, control, methods, comparisons
):
    verify(notes, out, "seal.csv", study)
    verify(notes, out, "report-lock.csv", study)
    report_scores(notes, out, "report-links.csv", RULES)

    def controls(file):
        return {
            r["name"]: r
            for r in csv_rows(notes / baseline / file)
            if r["method"] == control
        }

    excluded = {
        (r["name"], r["item"])
        for r in csv_rows(notes / PRIOR / "locations.csv")
        if "1" in (r["expanded"], r["peak"])
    }
    missing = {
        (r["name"], r["item"]) for r in csv_rows(notes / PRIOR / "loss.csv")
    } - excluded
    assert len(missing) == 165
    rows = {k: {"name": k[0], "item": k[1]} for k in sorted(missing)}

    def inspect(name, method, view, groups, ref):
        for j, flag in enumerate(locate(view, groups, ref), 1):
            key = (name, str(j))
            if key in missing:
                assert flag in (0, 1)
                rows[key][method] = flag

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        methods,
        controls("ordering.csv"),
        controls("evidence.csv"),
        control,
        methods,
        comparisons,
        inspect=inspect,
    )
    if control == "linked":
        old = {
            (r["name"], r["item"]): int(r["linked"])
            for r in csv_rows(notes / STUDY / "misses.csv")
        }
        assert old == {key: r["linked"] for key, r in rows.items()}
    else:
        assert all(r["expanded"] == 0 for r in rows.values())
    assert all(set(methods) <= r.keys() for r in rows.values())
    save(out / "misses.csv", list(rows.values()))


if __name__ == "__main__":
    if sys.argv[1] == "bands":
        evaluate(*map(Path, sys.argv[2:]), bands=True)
    else:
        {"build": fiction, "score": evaluate}[sys.argv[1]](*map(Path, sys.argv[2:]))
