"""One additional page, without replacing an already opened record."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from inventory import addresses
from pack_source import dump
from page import Reader
from reports import table
from topics import CAP, PAGE


def follow(current, alternatives, rank, fees, limit):
    votes = Counter(x for keys in alternatives for x in keys if x not in current)
    queue = sorted(
        (k for k in rank if k not in current), key=lambda k: rank[k] * fees[k]
    )
    result = {}
    for arm, order in (
        ("ordinary", queue),
        ("votes", sorted(queue, key=lambda k: -votes[k])),
    ):
        room = limit
        page = []
        for k in order:
            if fees[k] <= room:
                page.append(k)
                room -= fees[k]
        result[arm] = page
    return result


def compare(current, menus, rank, fees, limit):
    pages = follow(current, menus.values(), rank, fees, limit)
    cap = sum(fees[k] for k in pages["ordinary"])
    for arm, keys in (
        ("size", ("size",)),
        ("simple", ("size", "parent")),
        ("direct", ("direct",)),
        ("links", ("direct", "extended")),
        ("matched", tuple(menus)),
    ):
        pages[arm] = follow(current, [menus[k] for k in keys], rank, fees, cap)["votes"]
        assert sum(fees[k] for k in pages[arm]) <= cap
    return pages


def run(s, native, prior, main, out, dest):
    root = dest / "pages"
    root.mkdir(parents=True)
    for scope, turns, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(turns)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        budget = sum(fees.values()) // 2
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        first = json.loads((prior / "results" / name).read_text())
        pages = json.loads((main / "pages" / name).read_text())
        proposals = json.loads((out / "pages" / name).read_text())
        results = []
        for start, series, seq, plan in zip(
            first, pages, ranks, proposals, strict=True
        ):
            rank = {
                k: i
                for i, j in enumerate(seq, 1)
                for k in (r.keys[j], r.replies[j])
                if k
            }
            assert rank.keys() == fees.keys()
            room = budget
            current = []
            for k in start[CAP]["full"]["opened"] + [
                k for batch in series["wide"] for k in batch
            ]:
                if fees[k] > room:
                    break
                room -= fees[k]
                current.append(k)
            menus = {
                a: {k for batch in rows["50"] for k in batch}
                for a, rows in plan.items()
            }
            assert menus.pop("wide") == set(current).intersection(r.replies)
            results.append(
                {
                    "first": current,
                    "more": compare(set(current), menus, rank, fees, PAGE),
                }
            )
        (root / name).write_text(dump(results))
    incidents(native, out, dest)


def incidents(native, out, dest):
    raw = table(NOTES / "reports.csv")
    panels = defaultdict(dict)
    for row in json.loads((out / "incidents.json").read_text()):
        if row["cap"] == 50:
            panels[row["stage"], row["source"]][row["arm"]] = row
    result = []
    for case in propose(native):
        src = case["source"]
        opts = options(case)
        menus = panels[case["stage"], src]
        base = menus.pop("wide")
        original = set(base["links"])
        data, _ = deliver(raw, case, 10**7, "local")
        fees = {}
        for line in data.splitlines()[1:]:
            k = json.loads(line)[0][0]
            fees[k] = len(line) + 1
        assert fees.keys() == opts.keys()
        rank = {k: j for j, k in enumerate(fees, 1)}
        more = compare(
            original, {k: item["links"] for k, item in menus.items()}, rank, fees, 512
        )
        for arm, xs in more.items():
            if base["overflow"]:
                xs = []
            assert not original.intersection(xs)
            spent = sum(fees[k] for k in xs)
            assert spent <= 512
            result.append(
                {
                    **base,
                    "arm": arm,
                    "bytes": base["bytes"] + spent,
                    "links": {k: opts[k] for k in sorted(original | set(xs))},
                }
            )
    (dest / "incidents.json").write_text(dump(result))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
