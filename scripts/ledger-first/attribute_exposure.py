"""Post-freeze reach of a single potential corroboration. No score feedback."""

import sys
from collections import defaultdict
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from measure import save, sha
from premise_trial import packet, quote, select
from reader import load
from resolve_audit import labels

STAGES = ("pairs", "turn", "span", "relevant", "fits")


def visibility(base, rows, raw, p, r, pairs):
    a = rows[p] | {"links": [r], "conflict": False, "level": 0}
    if a["turn"] not in base["ids"]:
        return 0
    if quote(a, raw) not in excerpt(base["evidence"], a["turn"]):
        return 1
    if not select(base, [a], raw):
        return 2
    result = packet(base, [a], rows, raw, pairs)
    if result is None:
        return 3
    assert all(len(text) <= 16000 for text in result[0].values())
    return 4


def run(prev, lab, base, notes):
    source = prev / "source"
    packets = load(lab / "split/packets.json")
    pairs = {
        x["name"]: x["pairs"]
        for x in csv_rows(lab / "selection.csv")
        if x["arm"] == "joint"
    }
    links = defaultdict(list)
    for row in csv_rows(lab / "links.csv"):
        if row["set"] == "beam":
            links[row["scope"]].append(row)
    reach = {}
    for inv in csv_rows(source / "guarded/inventory.csv"):
        scope = inv["scope"]
        filename = scope + ".json"
        a, b = source / "guarded/claims" / filename, source / "inputs" / filename
        assert sha(a) == inv["claims_sha"] and sha(b) == inv["input_sha"]
        rows, raw = load(a), dict(load(b))
        for j in (1, 2):
            name = f"{scope}-{j}"
            items = []
            for link in links[scope]:
                p, r = int(link["p"]), int(link["r"])
                level = visibility(packets[name], rows, raw, p, r, pairs[name])
                items.append((link, level, rows[p]["turn"], rows[r]["turn"]))
            reach[name] = items
    assert len(reach) == 200
    groups = {n: g for n, _, _, g in labels(base)}
    assert sum(map(bool, groups.values())) == 195
    result = []
    for name, items in reach.items():
        g = groups[name]
        for kind in ("all", "luna", "provisional"):
            subset = [
                (v, a, b)
                for x, v, a, b in items
                if kind == "all"
                or (kind == "luna" and x["vote"] == "S")
                or (kind == "provisional" and x["state"] == "provisional")
            ]
            row = {
                "name": name,
                "kind": kind,
                **{
                    stage: sum(v >= i for v, _, _ in subset)
                    for i, stage in enumerate(STAGES)
                },
            }
            for i, key in ((0, "initial"), (4, "packed")):
                hits = [(a, b) for v, a, b in subset if v >= i]
                row[key + "_any"] = (
                    sum(bool({a, b} & (g[0] | g[1])) for a, b in hits) if g else ""
                )
                row[key + "_both"] = (
                    sum(
                        (a in g[0] and b in g[1]) or (a in g[1] and b in g[0])
                        for a, b in hits
                    )
                    if g
                    else ""
                )
            result.append(row)
    save(notes / "reach.csv", result)
    summary = []
    for kind in ("all", "luna", "provisional"):
        for k in list(result[0])[2:]:
            vals = [x[k] for x in result if x["kind"] == kind and x[k] != ""]
            summary.append(
                {
                    "kind": kind,
                    "stage": k,
                    "n": len(vals),
                    "questions": sum(bool(v) for v in vals),
                    "pair_instances": sum(vals),
                }
            )
    save(notes / "reach-summary.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
