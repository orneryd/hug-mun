"""Replay frozen verified links, rebuilding rank control and testing incremental signals."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from contribution import contribution, features, request
from dialogue_pack import chats
from frontier import CONTROLS
from measure import save
from preference import LIMIT
from protect import trade, votes
from read_review import snapshot
from selection import verified

ARMS = ("protected", "increment", "terms", "surface", "ungated", "small_gain")


def run(s, x, zroot, out):
    dest = out / "depth"
    dest.mkdir()
    totals = defaultdict(Counter)
    routes = Counter()
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        walks = json.loads((x / "walks" / name).read_text())
        pairs = dict(verified(x, name, walks))
        assert pairs == {u: k for k, u in parents.items()}
        qs = json.loads((x / "queries" / name).read_text())["reads"]
        view = json.loads((zroot / "routes" / name).read_text())
        pos = {k: i for i, k in enumerate(docs)}
        fn = scope + ".npz"
        with np.load(zroot / "depth" / fn) as z:
            assert z["ids"].tolist() == list(docs)
            frozen = {
                k: z[k]
                for k in ("protected", "protectedheld", "protectedcost", "eligiblemask")
            }
            data = {k: z[k] for a in CONTROLS for k in (a, a + "cost")}
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as z:
            seqs = z["mention"]
        for a in ARMS:
            data[a] = data["conditional"].copy()
            data[a + "cost"] = data["conditionalcost"].copy()
            data[a + "held"] = np.zeros_like(data[a], dtype=bool)
        cache = {}
        for label in ("eligible",):
            data[label + "mask"] = np.zeros_like(data["reports"], dtype=bool)
        for i, (q, walk, seq, route) in enumerate(
            zip(qs, walks["reads"], seqs, view, strict=True)
        ):
            ctl = data["conditional"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            page = {k for k, j in pos.items() if ctl[j] == 5}
            paid = int(data["conditionalcost"][i, 4])
            assert 0 < paid <= LIMIT
            ids = [r.keys[j] for j in seq]
            rank = votes(ids)
            linked = set(route["Linked"])
            guided = set(route["Guided"])
            pool = votes(walk["pool"])
            assert route["Starts"] == len(visible)
            assert linked == {pairs[u] for u in visible if u in pairs}
            assert guided == linked & pool.keys()
            assert len(route["Linked"]) == len(linked) and len(route["Guided"]) == len(
                guided
            )
            guide = votes([k for k in walk["pool"] if k in guided])
            old = set(walk["direct"]) | pool.keys()
            eligible = linked - visible - page
            removable = {k for k in page if k in parents and parents[k] not in groups}
            # Reports, dispute witnesses, and all earlier pages remain fixed.
            routes.update(
                questions=1,
                starts=len(visible),
                api_checks=route["Checks"],
                linked=len(linked),
                guided=len(guided),
                no_guide=int(not guided),
                no_link=int(not linked),
                unread=len(eligible),
                outside_old=len(eligible - old),
                no_eligible=int(not eligible),
                no_removable=int(not removable),
            )
            data["eligiblemask"][i, [pos[k] for k in eligible]] = True
            base = {
                k: rank[parents[k]] + pool.get(k, 0) + guide.get(k, 0)
                for k in eligible | removable
            }
            query = request(q["text"])
            points = {}
            surface = {}
            for k in base:
                if k not in cache:
                    cache[k] = (
                        features(docs[parents[k]]["content"]),
                        features(docs[k]["content"]),
                    )
                parent, reply = cache[k]
                points[k] = contribution(query, parent, reply)
                surface[k] = contribution(query, None, reply).total()
            delta = {k: p.total() for k, p in points.items()}
            for a in ARMS:
                bonus = (
                    surface
                    if a == "surface"
                    else {k: p.terms for k, p in points.items()}
                    if a == "terms"
                    else delta
                )
                values = (
                    base
                    if a == "protected"
                    else {k: v + 10000000 * bonus[k] for k, v in base.items()}
                )
                available = (
                    eligible
                    if a in ("protected", "ungated")
                    else {k for k in eligible if bonus[k]}
                )
                cap = 2000 if a == "small_gain" else 8000
                order = sorted(available, key=lambda k: (-values[k], k))
                take, drop, _ = trade(order, removable, values, fees, LIMIT - paid, cap)
                assert set(drop) <= removable and set(take) <= available
                cost = paid + sum(fees[k] for k in take) - sum(fees[k] for k in drop)
                assert 0 < cost <= LIMIT and sum(fees[k] for k in take) <= cap
                data[a][i, [pos[k] for k in drop]] = 255
                data[a][i, [pos[k] for k in take]] = 5
                data[a + "held"][i, [pos[k] for k in take]] = True
                data[a + "cost"][i, 4] = cost
                totals[a].update(
                    n=1,
                    empty=int(not order),
                    unchanged=int(not take),
                    candidates=len(order),
                    accepted=len(take),
                    guided=len(guided.intersection(take)),
                    outside_old=len(set(take) - old),
                    displaced=len(drop),
                    terms=sum(points[k].terms > 0 for k in take),
                    detail=sum(points[k].detail for k in take),
                    direct=sum(points[k].direct for k in take),
                    zero=sum(delta[k] == 0 for k in take),
                    small=sum(len(docs[k]["content"].split()) <= 12 for k in take),
                )
            routes.update(
                positive=sum(delta[k] > 0 for k in eligible),
                direct=sum(points[k].direct for k in eligible),
                detail=sum(points[k].detail for k in eligible),
            )
        for k, v in frozen.items():
            assert np.array_equal(v, data[k]), k
        np.savez_compressed(dest / fn, ids=list(docs), **data)
    save(out / "activity.csv", [dict(arm=a, **v) for a, v in totals.items()])
    save(out / "routing.csv", [dict(routes)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
