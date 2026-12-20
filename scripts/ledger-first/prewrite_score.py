"""Measure sealed timelines against both rubric versions. No draft text used."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from inventory_score import measure_packets
from joint_assignment_citations import measure
from measure import save
from prewrite import ARMS, STUDY, encode
from repeated_content import Content
from role_match_score import rotated_references
from single_event import STUDY as SINGLE
from source_inventory import STUDY as INVENTORY
from timeline_axes import keywords


def unpack(bank, rows):
    text, view = encode(bank, rows)
    addresses = [[int(k[1:]), a, b] for k, group in view.items() for a, b, _ in group]
    return len(text), addresses, view


def stage(row):
    if int(row["matched"]):
        return "aligned"
    if int(row["shown"]):
        return "unmatched_visible"
    if int(row["selected"]):
        return "unmatched_clipped"
    return "unmatched_outside" if int(row["graph"]) else "unmatched_unknown"


def run(s, notes, base, packets, out):
    from prewrite_extra import METHODS

    extra = out.name == "extra"
    arms = ("opening", *METHODS) if extra else ARMS
    control = "opening" if extra else "chain"
    prior = STUDY if extra else INVENTORY
    pairs = (
        tuple((control, m) for m in METHODS)
        if extra
        else (
            ("prior", "chain"),
            ("chain", "rank"),
            ("rank", "opening"),
            ("prior", "opening"),
        )
    )
    if out.name == "packing":
        arms = ("opening", "continue", "contiguous", "alternating")
        prior = STUDY
        control = "opening"
        pairs = tuple((control, m) for m in arms[1:]) + (
            ("continue", "alternating"),
            ("contiguous", "alternating"),
        )
    verify(
        notes,
        out,
        "seal.csv",
        STUDY + ("/" + out.name if out.name in ("extra", "packing") else ""),
    )

    def controls(file):
        return {
            r["name"]: r
            for r in csv_rows(notes / prior / file)
            if r["method"] == control
        }

    rows = {
        (r["name"], i): {
            "name": r["name"],
            "item": i,
            "stage": stage(r),
            "prior": int(r["shown"]),
        }
        for r in csv_rows(notes / SINGLE / "first.csv")
        for i in [int(r["item"])]
    }
    assert len(rows) == 1536

    def inspect(name, method, view, groups, targets):
        cited = {k for group in groups for option in group for k in option}
        lookup = {k: [keywords(x[2]) for x in view[k]] for k in cited & view.keys()}
        for i, y in enumerate(targets, 1):
            row = rows[name, i]
            row[method] = measure(groups, [y], lookup, True)[1]

    measure_packets(
        s,
        base,
        packets,
        out,
        Content(s, base, packets),
        rotated_references(s),
        arms,
        controls("ordering.csv"),
        controls("evidence.csv"),
        control,
        arms,
        pairs[-2:]
        if out.name == "packing"
        else ()
        if extra
        else (("rank", "opening"),),
        inspect=inspect,
        unpack_page=unpack,
    )
    bins = defaultdict(list)
    for r in rows.values():
        assert set(arms) <= r.keys()
        for g in (r["stage"], r["name"].split("-")[0], "all"):
            bins[g].append(r)
    assert len(bins["unmatched_outside"]) == 838
    totals = []
    for group, items in sorted(bins.items()):
        for a, b in pairs:
            totals.append(
                {
                    "group": group,
                    "from": a,
                    "to": b,
                    "items": len(items),
                    "before": sum(r[a] for r in items),
                    "after": sum(r[b] for r in items),
                    "gain": sum(r[b] > r[a] for r in items),
                    "lost": sum(r[b] < r[a] for r in items),
                }
            )
    save(out / "events.csv", list(rows.values()))
    save(out / "transitions.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
