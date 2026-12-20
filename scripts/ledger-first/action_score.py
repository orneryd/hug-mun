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


def report_ranks(target, terms, idf, edges):
    parts = actions("", [x[2] for x in target])
    arrays = search(parts, terms, idf, edges)

    def ranks(queues):
        keys = list(dict.fromkeys(rotate(queues)))
        points = {k: len(keys) - i for i, k in enumerate(keys)}
        return [points.get(k, 0) for k in terms]

    return tuple(map(ranks, arrays))


def fiction(notes, base, windows, out):
    build(notes, base, windows, out, rank=report_ranks)


def evaluate(s, notes, base, packets, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, out, "report-lock.csv", STUDY)
    report_scores(notes, out, "report-links.csv", RULES)

    def controls(file):
        return {
            r["name"]: r
            for r in csv_rows(notes / PRIOR / file)
            if r["method"] == "expanded"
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
        METHODS,
        controls("ordering.csv"),
        controls("evidence.csv"),
        "expanded",
        METHODS,
        (("parallel", "linked"), ("linked", "reserve")),
        inspect=inspect,
    )
    assert all(r["expanded"] == 0 and set(METHODS) <= r.keys() for r in rows.values())
    save(out / "misses.csv", list(rows.values()))


if __name__ == "__main__":
    {"build": fiction, "score": evaluate}[sys.argv[1]](*map(Path, sys.argv[2:]))
