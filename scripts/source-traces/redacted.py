"""Score the incident solver using only the guarded source selection and frozen other fields."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import PREVIOUS, decode, shortest, worlds
from clauses import csv_rows
from incident import invariant
from measure import save
from reader import load
from specialist_extract import fictional
from witness import conflicts, domains, mask


def solve(notes, prior, out):
    directory = notes / "temporal-agreement"
    records, spec = fictional(directory)
    masked = {k: t for k, n, t in load(out / "masked.json")}
    proposals = csv_rows(directory / "proposals.csv")
    available = {r["source"] for r in csv_rows(out / "filter.csv") if not r["parent"]}
    ranges = {
        r["report"]: r
        for r in csv_rows(notes / PREVIOUS / "ranges.csv")
        if r["mode"] == "incident" and r["cut"] == "arrival"
    }
    items = {}
    for i, r in enumerate(records):
        key = r["id"]
        if key not in available:
            continue
        assert r["text"] == masked[key]
        fields = decode(r, proposals[i], spec["places"])
        del fields["origin"]
        fields["pattern"] = mask(fields["pattern"], masked[key])
        items[i] = fields | {
            "lo": int(ranges[key]["lo"]),
            "hi": int(ranges[key]["hi"]),
            "received": int(r["received"]),
        }
    assert available == {v["id"] for v in items.values()}
    roads = shortest(spec["minimum_minutes_undirected"])
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", out)
    end = max(r["received"] for r in items.values())
    stages = (
        [("arrival", t) for t in sorted({r["received"] for r in items.values()})]
        + [("final", end)]
        + [
            (f"later{t}", t)
            for t in sorted({a[-1] for a in spec["anchors"] if a[-1] > end})
        ]
    )
    identity = {}
    order = {}
    for stage, cut in stages:
        pool = domains(items, spec["anchors"], roads, cut)
        hist = list(worlds(pool, bad, 0))
        assert hist
        for i in pool:
            if stage == "arrival" and items[i]["received"] != cut:
                continue
            identity[stage, items[i]["id"]] = " ".join(sorted({w[i][0] for w in hist}))
        for i, j in combinations(sorted(pool), 2):
            if (
                stage == "arrival"
                and max(items[i]["received"], items[j]["received"]) != cut
            ):
                continue
            order[stage, items[i]["id"], items[j]["id"]] = invariant(hist, i, j)
    # Require decision-level equality to the separate original-ID run before reusing its aggregate scores.
    assert identity == {
        (r["stage"], r["subject"]): r["candidates"]
        for r in csv_rows(out / "police/choices.csv")
    }
    assert order == {
        (r["stage"], r["a"], r["b"]): r["order"]
        for r in csv_rows(out / "police/joined/orders.csv")
        if r["method"] == "retain"
    }
    assert len(identity) == 90 and len(order) == 765
    save(
        out / "incidents.csv",
        [
            r
            for r in csv_rows(out / "police/joined/police.csv")
            if r["search"] in ("retain", "full")
        ],
    )


if __name__ == "__main__":
    solve(*map(Path, sys.argv[1:]))
