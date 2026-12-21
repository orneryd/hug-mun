"""Keep correlated candidate assignments together. No route key in enumeration."""

import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

from action_windows_tracks import domains, inputs, worlds
from fragment import run as fragment_run
from grade import clocks
from measure import save
from possible import NOTES, freeze


def pairs(hist, i, j):
    joint = {(h[i][:2], h[j][:2]) for h in hist}
    independent = set(product({x for x, _ in joint}, {y for _, y in joint}))
    assert joint and joint <= independent
    return independent, joint


def collapse(data):
    return {(a == b, (x > y) - (x < y)) for (a, x), (b, y) in data}


def build(s, out):
    items, rounds = freeze(s)
    _, spec, roads, _ = inputs(NOTES, s / "repeated-events-v1/windows")
    bad = {
        (i, j, t, u)
        for i, j in combinations(items, 2)
        for t in range(items[i]["lo"], items[i]["hi"] + 1)
        for u in range(items[j]["lo"], items[j]["hi"] + 1)
        if abs(t - u) < roads[items[i]["place"], items[j]["place"]]
    }
    ledger = json.loads((out / "domains.json").read_text())
    rows = []
    for stage, cut, claims, _ in rounds:
        if stage not in ("arrival", "final", "later31"):
            continue
        hist = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
        for i, j in combinations(sorted(claims), 2):
            a, b = items[i]["id"], items[j]["id"]
            key = a + "/" + b
            if stage == "arrival" and ledger["receipts"][key] != cut:
                continue
            (view,) = [
                v["payload"]["order"]
                for v in ledger["series"][key]
                if v["since"] <= cut and (v["until"] is None or cut < v["until"])
            ]
            independent, joint = pairs(hist, i, j)
            assert {o for _, o in collapse(joint)} == set(view["alternatives"])
            rows.append(
                {
                    "a": a,
                    "b": b,
                    "cut": cut,
                    "stage": stage,
                    "independent": sorted(independent),
                    "joint": sorted(joint),
                    "decision": None,
                }
            )
    assert len(rows) == 459
    (out / "joint.json").write_text(json.dumps(rows))


def evaluate(notes, out):
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        keys = {
            x["id"]: (x["entity"], int(x["truth_minute"]))
            for x in csv.DictReader(f)
            if x["id"] == x["origin"]
        }
    totals = defaultdict(Counter)
    for r in json.loads((out / "joint.json").read_text()):
        target = keys[r["a"]], keys[r["b"]]
        for arm in ("independent", "joint"):
            pairs = {(tuple(a), tuple(b)) for a, b in r[arm]}
            options = collapse(pairs)
            same = {v for v, _ in options}
            order = {t for _, t in options}
            totals[r["stage"], arm].update(
                n=1,
                possible_same=int(True in same),
                open_identity=int(len(same) > 1),
                open_order=int(len(order) > 1),
                open_either=int(len(options) > 1),
                choices=len(pairs),
                distinct_relations=len(options),
                contains=int(target in pairs),
                matches=int(collapse([target]) <= options),
                wrong_single=int(len(options) == 1 and collapse([target]) != options),
            )
    save(out / "pairs.csv", [dict(stage=k, arm=a, **v) for (k, a), v in totals.items()])
    clocks(notes, out)


if __name__ == "__main__":
    s, notes, out = map(Path, sys.argv[1:])
    build(s, out)
    evaluate(notes, out)
    fragment_run(s, notes, out)
