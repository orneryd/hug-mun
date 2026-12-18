"""Freeze event indices, graph walks and matched reader inputs before grading."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from assertion_ledger import collect
from assertion_walk import evaluate, given, insert, select, trial
from clauses import csv_rows
from endpoint_refs import fragments
from independent_gate import accepts
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from temporal_packets import LIMIT

MODES = ["turns", "assertions", "linked"]


def serialize(x):
    """Use JSON arrays for source pairs and identifiers on both sides of replay."""
    return x | {
        "terms": sorted(x["terms"]),
        "keys": [list(pair) for pair in sorted(x["keys"])],
        "sources": [list(pair) for pair in x["sources"]],
    }


def inventory(f, store, lab):
    folder = lab / "index"
    folder.mkdir(exist_ok=True)
    records = []
    for inv in csv_rows(store / "inventory.csv"):
        scope = inv["scope"]
        path = f / "inputs" / (scope + ".json")
        source = store / "store" / path.name
        assert sha(path) == inv["input_sha"] and sha(source) == inv["store_sha"]
        index, edges, counts, manifest = collect(scope, dict(load(path)), load(source))
        items = [serialize(x) for group in index.values() for x in group]
        target = folder / path.name
        write(target, items)
        records.append(
            {
                "scope": scope,
                **{
                    k: counts[k]
                    for k in (
                        "assertions",
                        "direct",
                        "neighbor",
                        "duration",
                        "offset",
                        "ambiguous",
                    )
                },
                "full": sum(bool(x["ordinal"]) for x in items),
                "multistep": sum(
                    len(x["history"]) >= 3 and "parent" in x for x in items
                ),
                "input": inv["input_sha"],
                "cells": inv["store_sha"],
                "manifest": manifest,
                "index": sha(target),
            }
        )
        assert len(edges) == counts["duration"] + counts["offset"]
        if len(records) % 20 == 0:
            print(len(records), flush=True)
    assert len(records) == 100
    save(lab / "inventory.csv", records)
    print({k: sum(r[k] for r in records) for k in list(records[0])[1:8]})


def read_index(lab, row):
    path = lab / "index" / (row["scope"] + ".json")
    assert sha(path) == row["index"]
    index = defaultdict(list)
    for x in load(path):
        x["terms"] = set(x["terms"])
        x["keys"] = {tuple(v) for v in x["keys"]}
        index[x["turn"]].append(x)
    return index


def run(prev, lab, hashes):
    frozen = {x["path"]: x["sha256"] for x in csv_rows(hashes)}
    for k in ("ranks.json", "split/packets.json", "qualified_chain/packets.json"):
        assert sha(prev / k) == frozen[k]
    base = load(prev / "split/packets.json")
    ranks = load(prev / "ranks.json")
    outputs = {k: {} for k in MODES}
    rows = []
    cases = []
    traces = []
    for inv in csv_rows(lab / "inventory.csv"):
        scope = inv["scope"]
        index = read_index(lab, inv)
        nodes = {x["key"]: x for v in index.values() for x in v}
        for x in nodes.values():
            if "parent" not in x:
                continue
            root = nodes[x["root"]]

            # Test traversal of every observed offset, independent of any question.
            case = trial(given(root), given(x), nodes)
            length = evaluate(case)
            assert length and length == x["pos"] - root["pos"]
            cases.append(case)
            traces.append(
                {
                    "scope": scope,
                    "root": root["key"],
                    "end": x["key"],
                    "method": x["method"],
                    "steps": len(case["path"]),
                    "days": length,
                    "dated": int(bool(root["ordinal"])),
                }
            )
        for j in (1, 2):
            name = f"{scope}-{j}"
            item = base[name]
            refs = fragments(item["question"])
            for mode in MODES:
                packet = item
                record = {
                    "name": name,
                    "arm": mode,
                    "parsed": int(bool(refs)),
                    "a": "",
                    "b": "",
                    "turn_a": "",
                    "turn_b": "",
                    "steps": 0,
                    "days": "",
                }
                if refs:
                    case, picks = select(
                        scope,
                        refs,
                        [ranks[name + k]["rrf"] for k in "AB"],
                        index,
                        mode,
                        eligible=False,
                    )
                    cases.append(case)
                    days = evaluate(case)
                    packet = insert(item, picks, days)
                    for side, (info, x) in zip("ab", picks, strict=True):
                        if accepts(info):
                            record[side] = x["key"]
                            record["turn_" + side] = info["turn"]
                    if days:
                        record.update(days=days, steps=len(case["path"]))
                assert len(packet["evidence"]) <= LIMIT
                outputs[mode][name] = packet
                rows.append(
                    record
                    | {
                        "packet": digest(packet["evidence"]),
                        "chars": len(packet["evidence"]),
                        "changed": int(packet != item),
                    }
                )
    assert len(rows) == 600 and len(cases) == 498 + len(traces)
    assert proof("AssertionWalk", cases) == [evaluate(x) for x in cases]
    write(lab / "cases.json", cases)
    write(lab / "walks.json", traces)
    save(lab / "decisions.csv", rows)
    for mode, packets in outputs.items():
        folder = lab / mode
        folder.mkdir(exist_ok=True)
        write(folder / "packets.json", packets)
        sel = [x for x in rows if x["arm"] == mode]
        print(
            mode,
            {k: sum(bool(x[k]) for x in sel) for k in ("a", "b", "days", "changed")},
            "both",
            sum(bool(x["a"] and x["b"]) for x in sel),
        )
    print("graph walks", len(traces), Counter(x["steps"] for x in traces))


if __name__ == "__main__":
    {"ingest": inventory, "run": run}[sys.argv[1]](*map(Path, sys.argv[2:]))
