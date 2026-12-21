"""Whole visible frontier, native link checks and last-page replacement policies."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from continue_paths import parents_first
from dialogue_pack import chats
from measure import save
from preference import LIMIT, preference, stream
from protect import trade, votes
from read_review import snapshot
from reply_paths import baseline, ranked
from selection import CONTROLS as PREVIOUS
from selection import verified

CONTROLS = PREVIOUS + ("exchange", "small")
ARMS = ("protected", "narrow", "no_guide", "compact", "slack", "unprotected")


def run(s, x, out):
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
        view = json.loads((out / "routes" / name).read_text())
        pos = {k: i for i, k in enumerate(docs)}
        fn = scope + ".npz"
        with np.load(x / "depth" / fn) as z:
            assert z["ids"].tolist() == list(docs)
            data = {k: z[k] for a in CONTROLS for k in (a, a + "cost")}
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as z:
            seqs = z["mention"]
        for a in ARMS:
            data[a] = data["conditional"].copy()
            data[a + "cost"] = data["conditionalcost"].copy()
            data[a + "held"] = np.zeros_like(data[a], dtype=bool)
        for label in ("linked", "guided", "eligible"):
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
            for label, keys in (
                ("linked", linked),
                ("guided", guided),
                ("eligible", eligible),
            ):
                data[label + "mask"][i, [pos[k] for k in keys]] = True
            score = {k: rank[parents[k]] + pool.get(k, 0) for k in eligible | removable}
            boosted = {k: n + guide.get(k, 0) for k, n in score.items()}
            zero = {k for k in visible if ctl[pos[k]] == 0}
            plain = ranked(baseline(ids, pairs, fees, zero), set())
            front = parents_first(
                ids, pairs, visible, fees, walk, preference(q["text"])
            )["conditional"]
            tail = list(dict.fromkeys(k for k in front + plain if k not in visible))
            for a in ARMS:
                values = score if a == "no_guide" else boosted
                available = eligible & old if a == "narrow" else eligible
                order = sorted(available, key=lambda k: (-values[k], k))
                cap = 2000 if a == "compact" else 8000
                movable = removable if a != "slack" else set()
                stats = totals[a]
                depth = data[a][i]
                if a == "unprotected":
                    # Same nominations and scores. Reserve first, then refill from the control.
                    take, _, _ = trade(order, (), values, fees, cap, cap)
                    pages, bills = stream(
                        list(dict.fromkeys(take + tail)),
                        fees,
                        groups,
                        parents,
                        visible,
                        1,
                    )
                    placed = set(pages[0])
                    depth[[pos[k] for k in page - placed]] = 255
                    depth[[pos[k] for k in placed - page]] = 5
                    cost = bills[0]
                else:
                    take, drop, rejected = trade(
                        order, movable, values, fees, LIMIT - paid, cap
                    )
                    stats.update(
                        rejected_value=rejected["value"],
                        rejected_space=rejected["space"],
                        rejected_cap=rejected["cap"],
                    )
                    placed = (page - set(drop)) | set(take)
                    assert page - movable <= placed
                    depth[[pos[k] for k in drop]] = 255
                    depth[[pos[k] for k in take]] = 5
                    cost = (
                        paid + sum(fees[k] for k in take) - sum(fees[k] for k in drop)
                    )
                assert set(take) <= placed and sum(fees[k] for k in take) <= cap
                assert all(parents[k] in visible for k in take)
                assert 0 < cost <= LIMIT
                if not take:
                    assert np.array_equal(depth, ctl) and cost == paid
                data[a + "cost"][i, 4] = cost
                data[a + "held"][i, [pos[k] for k in take]] = True
                stats.update(
                    n=1,
                    empty=int(not order),
                    unchanged=int(not take),
                    accepted=len(take),
                    guided=len(guided.intersection(take)),
                    beyond_old=len(set(take) - old),
                    added=len(placed - page),
                    displaced=len(page - placed),
                    displaced_reports=len(page - placed - parents.keys()),
                )
        np.savez_compressed(dest / fn, ids=list(docs), **data)
    save(
        out / "activity.csv",
        [
            dict(arm=a, **{k: v[k] for k in totals["protected"]})
            for a, v in totals.items()
        ],
    )
    save(out / "routing.csv", [dict(routes)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
