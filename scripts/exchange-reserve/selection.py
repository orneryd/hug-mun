"""Verified pair reservations, frozen before grading. No answer or citation labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from continue_paths import parents_first
from dialogue_pack import chats
from measure import save
from preference import preference, stream
from read_review import snapshot
from reply_paths import baseline, ranked

CONTROLS = ("reports", "ordinary", "conditional", "guided_cursor")
ARMS = ("exchange", "single", "no_vote", "visible", "cue", "small", "large")


def verified(out, name, walks):
    streams = json.loads((out / "streams" / name).read_text())
    edges = []
    role = "citation" if name.startswith("fiction-") else "reply"
    for row in streams:
        a, b = json.loads(row["form"])
        if (
            row["role"] != role
            or a == b
            or len(row["ids"]) != 2
            or set(row["ids"]) != {a, b}
        ):
            raise ValueError("cursor scope and endpoints disagree")
        edges.append([a, b])
    if edges != walks["pairs"] or len(set(map(tuple, edges))) != len(edges):
        raise ValueError("unverified graph link")
    return edges


def candidate_order(ids, walk, parents, guidance):
    # Stable ties follow direct, then text-pool order. Guided is a subset of the pool.
    rank = {k: i for i, k in enumerate(ids)}
    text = {k: 1 / (25 + i) for i, k in enumerate(walk["pool"])}
    guided = {k: 1 / (25 + i) for i, k in enumerate(walk["guided"])}
    assert guided.keys() <= text.keys()
    candidates = dict.fromkeys(walk["direct"] + walk["pool"])

    def vote(k):
        return (
            1 / (25 + rank[parents[k]])
            + text.get(k, 0)
            + (guided.get(k, 0) if guidance else 0)
        )

    return sorted(candidates, key=lambda k: -vote(k))


def reserve(order, arm, cap, shown, parents, groups, fees):
    chosen = []
    extra = set()
    spent = 0
    for k in order:
        u = parents[k]
        if arm == "visible" and u not in shown:
            continue
        unit = (k,) if arm == "single" else (u, k)
        if all(x in shown or x in extra for x in unit):
            continue
        missing = set(unit).union(groups.get(u, ())) - shown - extra
        cost = sum(fees[x] for x in missing)
        if spent + cost <= cap:
            chosen.append(k)
            extra.update(missing)
            spent += cost
    return chosen, extra, spent


def run(s, w, out):
    dest = out / "depth"
    dest.mkdir()
    activity = defaultdict(Counter)
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        walks = json.loads((out / "walks" / name).read_text())
        pairs = dict(verified(out, name, walks))
        assert pairs == {u: k for k, u in parents.items()}
        qs = json.loads((out / "queries" / name).read_text())["reads"]
        pos = {k: j for j, k in enumerate(docs)}
        fn = scope + ".npz"
        with np.load(w / "depth" / fn) as z:
            assert z["ids"].tolist() == list(docs)
            data = {k: z[k] for a in CONTROLS for k in (a, a + "cost")}
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as z:
            seqs = z["mention"]
        for a in ARMS:
            data[a] = data["reports"].copy()
            data[a + "cost"] = data["reportscost"].copy()
            data[a + "held"] = np.zeros_like(data["reports"], dtype=bool)
        users = [pos[u] for u in pairs]
        replies = [pos[k] for k in pairs.values()]
        for i, (q, walk, seq) in enumerate(zip(qs, walks["reads"], seqs, strict=True)):
            d = data["reports"][i]
            shown = {k for k, j in pos.items() if d[j] <= 4}
            zero = {k for k, j in pos.items() if d[j] == 0}
            ids = [r.keys[j] for j in seq]
            cue = preference(q["text"])
            base = ranked(baseline(ids, pairs, fees, zero), set())
            front = parents_first(ids, pairs, shown, fees, walk, cue)["conditional"]
            tail = list(dict.fromkeys(k for k in front + base if k not in shown))
            pri = candidate_order(ids, walk, parents, True)
            plain = candidate_order(ids, walk, parents, False)
            guide = set(walk["guided"])
            for a in ("conditional", *ARMS):
                ctl = data["conditional"][i]
                depth = data[a][i]
                if a != "conditional":
                    order = plain if a == "no_vote" else pri
                    if a == "cue" and cue != "assistant":
                        order = []
                    cap = {"small": 2000, "large": 16000}.get(a, 8000)
                    chosen, extra, spent = reserve(
                        order, a, cap, shown, parents, groups, fees
                    )
                    # Restore the same tail after charging the atomic prefix and its disputes.
                    prefix = [x for k in chosen for x in (parents[k], k) if x in extra]
                    queue = list(dict.fromkeys(prefix + tail))
                    pages, bill = stream(queue, fees, groups, parents, shown, 1)
                    if pages:
                        depth[[pos[k] for k in pages[0]]] = 5
                    paid = (bill or [0])[0]
                    data[a + "cost"][i, 4] = paid
                    assert all(depth[pos[k]] == 5 for k in extra)
                    assert a == "single" or all(
                        depth[pos[parents[k]]] <= 5 and depth[pos[k]] <= 5
                        for k in chosen
                    )
                    assert spent == sum(fees[k] for k in extra) <= cap
                    if not extra:
                        assert (
                            np.array_equal(depth, ctl)
                            and paid == data["conditionalcost"][i, 4]
                        )
                    data[a + "held"][i, [pos[k] for k in extra]] = True
                    activity[a].update(
                        reserved=len(chosen),
                        reserved_bytes=spent,
                        with_guided=int(bool(guide.intersection(chosen))),
                        no_reservation=int(not chosen),
                        vote_changes=int(pri != plain),
                    )
                activity[a].update(
                    n=1,
                    no_guided=int(not guide),
                    changed=int(not np.array_equal(ctl, depth)),
                    added=int(np.sum(depth < ctl)),
                    displaced=int(np.sum(depth > ctl)),
                    complete_pairs=int(
                        np.sum((depth[users] <= 5) & (depth[replies] <= 5))
                    ),
                )
        np.savez_compressed(dest / fn, ids=list(docs), **data)
    save(
        out / "activity.csv",
        [
            dict(arm=a, **{k: v[k] for k in activity["exchange"]})
            for a, v in activity.items()
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
