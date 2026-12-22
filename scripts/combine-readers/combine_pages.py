"""Combine sealed candidate decisions only. No references or judgments."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from merge_reader import ARMS, choose, signal, strength
from owner_rank import correction, extract, question, side
from preference import LIMIT
from protect import votes
from read_pairs import CONTROLS
from read_review import snapshot
from selection import verified

PRIOR = ("tight", "neutral_pair", "owner", "compact_pair")
BASE = CONTROLS + ("neutral_pair", "owner", "compact_pair")


def run(s, x, z, prior, out):
    dest = out / "depth"
    dest.mkdir()
    counts = defaultdict(Counter)
    routes = Counter()
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        keys = list(docs)
        path = scope + ".npz"
        name = scope + ".json"
        walk = json.loads((x / "walks" / name).read_text())
        pairs = dict(verified(x, name, walk))
        assert pairs == {v: k for k, v in parents.items()}
        assert all(
            pos[a] < pos[b]
            and docs[a]["role"] == "user"
            and docs[b]["role"] == "assistant"
            for a, b in pairs.items()
        )
        qs = json.loads((x / "queries" / name).read_text())["reads"]
        graph = json.loads((z / "routes" / name).read_text())
        with np.load(prior / "depth" / path) as f:
            d = {k: f[k] for a in BASE for k in (a, a + "cost")}
            for k in ("ids", "eligiblemask", *(a + "held" for a in PRIOR)):
                d[k] = f[k]
        assert d["ids"].tolist() == keys
        with np.load(s / "distinct-evidence-v1/replay/orders" / path) as f:
            orders = f["mention"]
        for a in ARMS:
            source = "conditional" if a in ("pair_alone", "rebuild") else "tight"
            d[a] = d[source].copy()
            d[a + "cost"] = d[source + "cost"].copy()
            d[a + "held"] = (
                np.zeros_like(d["tightheld"])
                if source == "conditional"
                else d["tightheld"].copy()
            )
        routes.update(histories=1, links=len(pairs))
        for i, (entry, w, g, order) in enumerate(
            zip(qs, walk["reads"], graph, orders, strict=True)
        ):
            q = question(entry["text"])
            ctl = d["conditional"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            page = {k for k, j in pos.items() if ctl[j] == 5}
            linked = set(g["Linked"])
            hits = set(g["Guided"])
            assert g["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            assert hits == linked & set(w["pool"])
            allowed = linked - visible - page
            assert {pos[k] for k in allowed} == set(
                np.flatnonzero(d["eligiblemask"][i])
            )
            t, n = (
                {keys[j] for j in np.flatnonzero(d[a + "held"][i])} for a in PRIOR[:2]
            )
            assert (t | n) <= allowed
            movable = {k for k in page if k in parents and parents[k] not in groups}
            removed = {k for k in page if d["tight"][i, pos[k]] > 5}
            assert removed <= movable
            spent = sum(fees[k] for k in t)
            paid = int(d["conditionalcost"][i, 4])
            assert (
                spent <= 2000
                and paid + spent - sum(fees[k] for k in removed) == d["tightcost"][i, 4]
            )
            pins = {k for k in movable if correction(docs[k]["content"])}
            pool = votes(w["pool"])
            parents_rank = votes([reader.keys[j] for j in order])
            boost = votes([k for k in w["pool"] if k in hits])
            rank = {
                k: parents_rank[parents[k]] + pool.get(k, 0) for k in movable | t | n
            }
            sig = {}
            for k in rank:
                left, right = [
                    side(q, extract(docs[j]["content"], q.words))
                    for j in (parents[k], k)
                ]
                sig[k] = signal(left, right)
            assert all(sig[k].qualifies for k in n)
            routes.update(
                queries=1,
                starts=len(visible),
                eligible=len(allowed),
                no_link=int(not allowed),
                no_guided=int(not hits),
                first=len(t),
                second=len(n),
                both=len(t & n),
                new=len(n - t),
                no_new=int(not n - t),
                guided_new=len((n - t) & hits),
                ties=int(len({strength(sig[k]) for k in n - t}) < len(n - t)),
            )
            for a in ARMS:
                start = a not in ("pair_alone", "rebuild")
                bids = (n - t) if start else n | t if a == "rebuild" else n
                available = movable - removed if start else movable
                fee = int(d[a + "cost"][i, 4])
                take, drop, stats = choose(
                    a,
                    q.role,
                    sig,
                    bids,
                    available,
                    pins,
                    fees,
                    LIMIT - fee,
                    spent if start else 0,
                    hits,
                    rank,
                    boost,
                )
                assert set(take) <= bids and set(drop) <= available - pins
                selected = [pos[k] for k in take]
                d[a][i, selected] = 5
                d[a][i, [pos[k] for k in drop]] = 255
                d[a + "held"][i, selected] = True
                added = sum(fees[k] for k in take)
                cost = fee + added - sum(fees[k] for k in drop)
                d[a + "cost"][i, 4] = cost
                total = added + (spent if start else 0)
                assert total <= (2000 if a == "compact" else 8000) and 0 < cost <= LIMIT
                assert np.array_equal(d[a + "held"][i], (d[a][i] <= 5) & (ctl > 5))
                c = counts[a]
                c.update(
                    n=1,
                    changed=int(bool(take)),
                    added=len(take),
                    guided=sum(k in hits for k in take),
                    removed=len(drop),
                    bytes=added,
                    total_bytes=total,
                    cap=stats["cap"],
                    margin=stats["margin"],
                    space=stats["space"],
                    no_refund=int(not stats["open_slots"]),
                    different=int(not np.array_equal(d[a][i], d["combined"][i])),
                )
        np.savez_compressed(dest / path, **d)
    assert routes["queries"] == 2000
    save(out / "proposals.csv", [dict(routes)])
    save(out / "moves.csv", [dict(arm=a, **v) for a, v in counts.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
