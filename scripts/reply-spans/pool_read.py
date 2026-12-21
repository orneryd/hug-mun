"""Separate the effect of added capacity from the effect of a preview gate."""

import json
import sys
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader

from extra import expand
from grade_spans import evaluate
from reports_span import reports

MODES = ("protected", "full", "rank", "cost", "any_rank", "any_cost")


def read_more(first, prices, candidates, budget, by_cost):
    initial = set(first["opened"])
    queue = sorted(candidates, key=lambda x: x[0] * prices[x[1]] if by_cost else x[0])
    assert len({k for _, k in queue}) == len(queue)
    assert not first["spans"]
    opened = first["opened"].copy()
    left = budget
    for _, k in queue:
        if k not in initial and prices[k] <= left:
            opened.append(k)
            left -= prices[k]
    return {
        "opened": opened,
        "bytes": first["bytes"] + budget - left,
        "spans": [],
        "preview": 0,
    }


def fixture(arms, cap, extra, records, parents, prices):
    control, _ = expand(arms, cap, extra, records, parents, prices)
    old = arms["protected"]
    # The fixture reader builds records in graph order with the seed first.
    assert next(iter(records)) == old["opened"][0]
    candidates = list(enumerate(list(records)[1:], 1))
    result = {"protected": old, "full": control["full"]}
    for mode in ("rank", "cost"):
        result[mode] = read_more(old, prices, candidates, extra, mode == "cost")
    return result, {k: extra if k != "protected" else 0 for k in result}


def run(s, native, base, out):
    folder = out / "results"
    folder.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        prices = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        name = scope + ".json"
        with np.load(
            s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")
        ) as data:
            orders = data["mention"]
        results = []
        for case, seq in zip(
            json.loads((base / "results" / name).read_text()), orders, strict=True
        ):
            turn = {}
            for cap in LIMITS:
                previous = case[str(cap)]
                first = previous["protected"]
                arms = {"protected": first, "full": previous["full"]}
                for any_role in (False, True):
                    eligible = [
                        (j, k)
                        for j, i in enumerate(seq[: cap // 128], 1)
                        for k in (r.keys[i] if any_role else None, r.replies[i])
                        if k
                    ]
                    for column in ("rank", "cost"):
                        key = ("any_" if any_role else "") + column
                        arms[key] = read_more(
                            first, prices, eligible, 32000, column == "cost"
                        )
                turn[cap] = arms
            results.append(turn)
        assert len(results) == 20
        (folder / name).write_text(dump(results))
    evaluate(
        s,
        out,
        modes=MODES,
        allowances={k: 32000 if k != "protected" else 0 for k in MODES},
        may_add_starters=("any_rank", "any_cost"),
    )
    reports(native, out, fixture)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
