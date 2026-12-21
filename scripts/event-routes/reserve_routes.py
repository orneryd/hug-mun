"""Decline an incomplete dispute group. Unused protected space returns to the common pool."""

import json
import sys
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from pack_source import dump
from read_review import snapshot
from reports import table
from review import required

from cost import rankings
from routes import SIZES

SHARES = {"whole": 0, "quarter": 4, "half": 2}
ARMS = ("ordinary", "priced", *SHARES)
PAIRS = (
    ("priced", "ordinary"),
    ("whole", "priced"),
    ("quarter", "whole"),
    ("half", "whole"),
    ("quarter", "priced"),
    ("half", "priced"),
)


def allocate(order, fees, groups, parents, base, limit, share, second, header=True):
    touched = bool(required(base, parents, groups))
    result = []
    seen = set(base)
    remaining = limit

    def status(challenged):
        return ["disputed" if challenged else "unverified", [], [], []]

    charge = {x: len(wire(status(x))) if header else 0 for x in (True, False)}
    remaining -= charge[touched]
    pending = set()

    def take(candidates, budget):
        nonlocal touched, remaining
        for k in candidates:
            if k in seen:
                continue
            group = groups.get(parents.get(k, k), ())
            add = [k] + [j for j in group if j not in seen and j != k]
            changed = touched or bool(group)
            price = sum(fees[j] for j in add) + charge[changed] - charge[touched]
            if price > min(remaining, budget):
                if group:
                    pending.add(k)
                continue
            result.extend(add)
            seen.update(add)
            touched = changed
            budget -= price
            remaining -= price
            if budget < 1:
                break

    if share:
        each = remaining // share
        for channel in (False, True):
            take((k for k in order if (k in second) == channel), each)
    take(order, remaining)
    return {
        "more": result,
        "header": status(touched),
        "cost": limit - remaining,
        "deferred": len(pending - seen),
    }


def beam(s, control, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        r, _, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        packets = json.loads((control / "pages" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        for seq, packet in zip(ranks, packets, strict=True):
            users = {
                r.keys[j]: [k for k in (r.keys[j], r.replies[j]) if k] for j in seq
            }
            for row in packet.values():
                base = set(row["seen"])
                unread = {
                    u: [k for k in ids if k not in base]
                    for u, ids in users.items()
                    if not base.issuperset(ids)
                }
                order = next(
                    v
                    for a, _, v in rankings(list(unread), unread, fees, [])
                    if a == "priced"
                )
                row["runs"] = {a: row["runs"][a] for a in ("ordinary", "priced")}
                for a, share in SHARES.items():
                    results = {
                        limit: allocate(
                            order, fees, groups, parents, base, limit, share, parents
                        )
                        for limit in SIZES
                    }
                    row["runs"][a] = {"results": results, "available": []}
        (dest / name).write_text(dump(packets))


def fiction(s, prior, control, out):
    records = json.loads((control / "incidents.json").read_text())
    rows = [v for v in records if v["arm"] in ("ordinary", "priced")]
    initial = {
        (v["stage"], v["cap"], v["source"]): v
        for v in json.loads((prior / "main/incidents.json").read_text())
        if v["arm"] == "initial"
    }
    raw = table(NOTES / "reports.csv")
    for case in propose(s / "evidence-stop-v1/native"):
        opts = options(case)
        view, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in view.splitlines()[1:]}
        for cap in (512, 1024):
            root = initial.pop((case["stage"], cap, case["source"]))
            remaining = [k for k in fees if k not in root["links"]]
            order = next(
                v
                for a, _, v in rankings(
                    remaining, {k: [k] for k in remaining}, fees, []
                )
                if a == "priced"
            )
            for a, share in SHARES.items():
                result = allocate(
                    order,
                    fees,
                    {},
                    {},
                    set(),
                    512,
                    share,
                    {k for k in remaining if not opts[k][0]},
                    header=False,
                )
                links = {**root["links"], **{k: opts[k] for k in result["more"]}}
                rows.append(
                    {
                        **root,
                        "arm": a,
                        "links": links,
                        "bytes": root["bytes"] + result["cost"],
                        "available": 0,
                    }
                )
    assert not initial
    (out / "incidents.json").write_bytes(wire(rows))


if __name__ == "__main__":
    s, prior, control, out = map(Path, sys.argv[1:])
    beam(s, control, out)
    fiction(s, prior, control, out)
