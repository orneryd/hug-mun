"""Replay the same authorized reply candidates. Only the scoring unit changes."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from contribution import features, request
from dialogue_pack import chats
from frontier import CONTROLS as ORIGINAL
from local_score import prepare, score
from measure import save
from preference import LIMIT
from protect import trade, votes
from read_review import snapshot
from selection import verified

CONTROLS = ORIGINAL + ("protected",)
TRIALS = ("peak", "local", "first", "tight", "no_boost")
ARMS = ("increment",) + TRIALS


def run(s, x, z, y, out):
    dest = out / "depth"
    dest.mkdir()
    totals = defaultdict(Counter)
    stats = Counter()
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        name = scope + ".json"
        fn = scope + ".npz"
        walks = json.loads((x / "walks" / name).read_text())
        pairs = dict(verified(x, name, walks))
        assert pairs == {u: k for k, u in parents.items()}
        qs = json.loads((x / "queries" / name).read_text())["reads"]
        routes = json.loads((z / "routes" / name).read_text())
        with np.load(y / "depth" / fn) as old:
            d = {k: old[k] for a in CONTROLS + ("increment",) for k in (a, a + "cost")}
            for k in ("ids", "incrementheld", "eligiblemask"):
                d[k] = old[k]
            assert d["ids"].tolist() == list(docs)
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as seqs:
            orders = seqs["mention"]
        for a in TRIALS:
            d[a] = d["conditional"].copy()
            d[a + "cost"] = d["conditionalcost"].copy()
            d[a + "held"] = np.zeros_like(d[a], dtype=bool)
        d["bonus"] = np.zeros_like(d["conditional"], dtype=np.uint8)
        cache = {}
        for i, (q, walk, route, order) in enumerate(
            zip(qs, walks["reads"], routes, orders, strict=True)
        ):
            ctl = d["conditional"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            page = {k for k, j in pos.items() if ctl[j] == 5}
            paid = int(d["conditionalcost"][i, 4])
            linked = set(route["Linked"])
            guided = set(route["Guided"])
            pool = votes(walk["pool"])
            assert route["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            assert guided == linked & pool.keys()
            eligible = linked - visible - page
            assert {pos[k] for k in eligible} == set(
                np.flatnonzero(d["eligiblemask"][i])
            )
            movable = {k for k in page if k in parents and parents[k] not in groups}
            ranks = votes([reader.keys[j] for j in order])
            boost = votes([k for k in walk["pool"] if k in guided])
            base = {k: ranks[parents[k]] + pool.get(k, 0) for k in eligible | movable}
            query = request(q["text"])
            peaks = {}
            for k in base:
                if k not in cache:
                    pieces = prepare(docs[k]["content"])
                    cache[k] = features(docs[parents[k]]["content"]), pieces
                    stats.update(
                        bodies=1,
                        parts=len(pieces),
                        empty=int(not pieces),
                        single=int(len(pieces) == 1),
                    )
                peaks[k] = score(query, *cache[k])
                d["bonus"][i, pos[k]] = peaks[k].best
            stats.update(
                questions=1,
                starts=len(visible),
                guided=len(guided),
                no_guided=int(not guided),
                eligible=len(eligible),
                no_eligible=int(not eligible),
                no_movable=int(not movable),
            )
            for a in TRIALS:
                bonus = {
                    k: p.first if a == "first" else p.local if a == "local" else p.best
                    for k, p in peaks.items()
                }
                value = {
                    k: n
                    + (0 if a == "no_boost" else boost.get(k, 0))
                    + 10000000 * bonus[k]
                    for k, n in base.items()
                }
                queue = sorted(
                    (k for k in eligible if bonus[k]), key=lambda k: (-value[k], k)
                )
                cap = 2000 if a == "tight" else 8000
                take, drop, _ = trade(queue, movable, value, fees, LIMIT - paid, cap)
                assert (
                    set(drop) <= movable
                    and set(take) <= eligible
                    and len(set(take)) == len(take)
                )
                added = sum(fees[k] for k in take)
                cost = paid + added - sum(fees[k] for k in drop)
                assert 0 < cost <= LIMIT and added <= cap
                chosen = [pos[k] for k in take]
                d[a][i, [pos[k] for k in drop]] = 255
                d[a][i, chosen] = 5
                d[a + "held"][i, chosen] = True
                d[a + "cost"][i, 4] = cost
                totals[a].update(
                    n=1,
                    positive=len(queue),
                    no_signal=int(not queue),
                    unchanged=int(not take),
                    added=len(take),
                    charged=added,
                    displaced=len(drop),
                    guided=sum(k in guided for k in take),
                    different_from_whole=int(
                        not np.array_equal(d[a][i], d["increment"][i])
                    ),
                )
                if a == "peak":
                    stats.update(
                        later=sum(peaks[k].index > 0 for k in take),
                        parent_only=sum(peaks[k].local == 0 for k in take),
                    )
        np.savez_compressed(dest / fn, **d)
    save(out / "activity.csv", [dict(arm=a, **v) for a, v in totals.items()])
    save(out / "routing.csv", [dict(stats)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
