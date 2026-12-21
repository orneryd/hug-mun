"""Read two disjoint classes without using question type to choose the class."""

import json
import sys
from collections import Counter, deque
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader
from reports import table
from topics import PAGE

from delta import continue_pages


def balance(order, priority, fees):
    lanes = [deque(), deque()]
    for k in order:
        lanes[int(k not in priority)].append(k)
    cost = [0, 0]
    while all(lanes):
        side = int(cost[0] > cost[1])
        k = lanes[side].popleft()
        cost[side] += fees[k]
        yield k
    yield from lanes[0]
    yield from lanes[1]


def alternatives(original, byrank, priority, fees, limit):
    assert len(original) == len(set(original)) and set(original) == set(byrank)
    for arm, queue in (
        ("direct", original),
        ("first", sorted(original, key=lambda k: k not in priority)),
        ("balance", balance(original, priority, fees)),
        ("rank", balance(byrank, priority, fees)),
    ):
        pages, miss = continue_pages(queue, fees, limit)
        assert not miss and set(original) == {k for p in pages for k in p}
        yield arm, pages


def run(s, native, prior, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    counts = Counter()
    for scope, turns, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        users = set(r.keys)
        _, docs = addresses(turns)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        records = json.loads((prior / "tail" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        results = []
        for record, seq in zip(records, ranks, strict=True):
            old, lost = record["direct"]
            original = [k for p in old for k in p]
            allowed = set(original)
            byrank = [k for j in seq for k in (r.keys[j], r.replies[j]) if k in allowed]
            counts.update(
                n=1,
                users=len(allowed & users),
                replies=len(allowed - users),
                both=int(bool(allowed & users) and bool(allowed - users)),
                oversize=len(lost),
            )
            result = dict(alternatives(original, byrank, users, fees, PAGE))
            assert result["direct"] == old
            results.append(result)
        (dest / name).write_text(dump(results))
    save(out / "activity.csv", [dict(counts)])
    incidents(native, prior, out)


def incidents(native, prior, out):
    raw = table(NOTES / "reports.csv")
    base = {
        (r["stage"], r["source"]): r
        for r in json.loads((prior / "incidents.json").read_text())
        if r["arm"] == "direct"
    }
    rows = []
    counts = Counter()
    for case in propose(native):
        start = base.pop((case["stage"], case["source"]))
        opts = options(case)
        data, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in data.splitlines()[1:]}
        todo = [
            k
            for k in fees
            if k not in start["links"] and not start["overflow"] and fees[k] <= 512
        ]
        conditional = {k for k in todo if opts[k][0]}
        counts.update(
            n=1,
            empty=int(not todo),
            both=int(0 < len(conditional) < len(todo)),
            overflow=int(start["overflow"]),
        )
        graph_rank = {k: j for j, k in enumerate(fees, 1)}
        bycost = sorted(todo, key=lambda k: graph_rank[k] * fees[k])
        for arm, pages in alternatives(bycost, todo, conditional, fees, 512):
            if arm == "direct":
                pages, _ = continue_pages(todo, fees, 512)
            for cut in (1, 2, "end"):
                sent = [
                    k for page in (pages if cut == "end" else pages[:cut]) for k in page
                ]
                rows.append(
                    {
                        **start,
                        "arm": arm + "_" + str(cut),
                        "links": {**start["links"], **{k: opts[k] for k in sent}},
                        "bytes": start["bytes"] + sum(fees[k] for k in sent),
                    }
                )
    assert not base
    (out / "incidents.json").write_text(dump(rows))
    save(out / "report_activity.csv", [dict(counts)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
