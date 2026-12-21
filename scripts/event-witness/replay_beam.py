"""Replay frozen authenticated reply links. Vary the replacement witness only."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from contribution import request
from cover import select
from dialogue_pack import chats
from measure import save
from pick import CONTROLS as PRIOR
from preference import LIMIT
from protect import votes
from read_review import snapshot
from selection import verified

from bound_fields import load, masks_for

CONTROLS = PRIOR + ("increment",)
TRIALS = ("cover", "single", "event", "bound", "pinned", "small_bound", "no_vote")
ARMS = ("peak", "tight") + TRIALS


def run(s, x, z, u, prior, ledger, out):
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
        qs = [
            request(q["text"])
            for q in json.loads((x / "queries" / name).read_text())["reads"]
        ]
        vocabulary = set().union(*(q[0] for q in qs))
        routes = json.loads((z / "routes" / name).read_text())
        with np.load(u / "depth" / fn) as old:
            d = {
                k: old[k] for a in CONTROLS + ("peak", "tight") for k in (a, a + "cost")
            }
            for k in ("ids", "peakheld", "tightheld", "eligiblemask"):
                d[k] = old[k]
            bonus = old["bonus"]
            assert d["ids"].tolist() == list(docs)
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as seqs:
            orders = seqs["mention"]
        for a in TRIALS:
            d[a] = d["conditional"].copy()
            d[a + "cost"] = d["conditionalcost"].copy()
            d[a + "held"] = np.zeros_like(d[a], dtype=bool)
        index = load(ledger, scope, docs, parents, vocabulary)
        with np.load(prior / "depth" / fn) as orig:
            frozen = {key: orig[key] for key in ("cover", "covercost", "coverheld")}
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
            fixed = visible | (page - movable)
            ranks = votes([reader.keys[j] for j in order])
            boost = votes([k for k in walk["pool"] if k in guided])
            base = {
                k: ranks[parents[k]] + pool.get(k, 0) + 10000000 * int(bonus[i, pos[k]])
                for k in eligible | movable
            }
            guided_rank = {k: n + boost.get(k, 0) for k, n in base.items()}
            keys = fixed | base.keys()
            tables, reward, counts = masks_for(q, index, keys, movable)
            stats.update(counts)
            stats.update(
                questions=1,
                starts=len(visible),
                eligible=len(eligible),
                no_eligible=int(not eligible),
                no_movable=int(not movable),
                no_guided=int(not guided),
                guided=len(guided),
                no_fields=int(not reward),
                fields=reward.bit_count(),
            )
            for a in TRIALS:
                cap = 2000 if a == "small_bound" else 8000
                mask = tables["bound" if a in ("small_bound", "no_vote") else a]
                take, drop, counts = select(
                    fixed,
                    movable,
                    eligible,
                    mask,
                    reward,
                    base if a == "no_vote" else guided_rank,
                    fees,
                    LIMIT - paid,
                    cap,
                )
                assert not counts["lost_any"]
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
                totals[a].update(counts)
                totals[a].update(
                    n=1,
                    unchanged=int(not take),
                    added=len(take),
                    charged=added,
                    displaced=len(drop),
                    guided=sum(k in guided for k in take),
                    different_from_union=int(
                        not np.array_equal(d[a][i], d["cover"][i])
                    ),
                )
            stats.update(
                diff_pin=int(not np.array_equal(d["bound"][i], d["pinned"][i])),
                diff_event=int(not np.array_equal(d["bound"][i], d["event"][i])),
                diff_single=int(not np.array_equal(d["bound"][i], d["single"][i])),
            )
        for key, expected in frozen.items():
            assert np.array_equal(d[key], expected), key
        np.savez_compressed(dest / fn, **d)
    columns = sorted(set().union(*(set(v) for v in totals.values())))
    save(
        out / "activity.csv",
        [dict(arm=a, **{k: v[k] for k in columns}) for a, v in totals.items()],
    )
    save(out / "routing.csv", [dict(stats)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
