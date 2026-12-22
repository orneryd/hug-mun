"""Re-evaluate all the direct neighbors on the frozen authorized frontier."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from owner_rank import ARMS, SOURCES, correction, exchange, extract, question, side
from preference import LIMIT
from protect import votes
from read_review import snapshot
from select_event import BASE
from selection import verified

CONTROLS = BASE + ("focused",)


def run(s, x, z, previous, out, *, arms=ARMS, rerank=None, planner=None):
    dest = out / "depth"
    dest.mkdir()
    totals = defaultdict(Counter)
    stats = Counter()
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        if planner is not None:
            planner.open_scope(scope, docs, parents, spans)
        pos = {k: i for i, k in enumerate(docs)}
        name = scope + ".json"
        path = scope + ".npz"
        walks = json.loads((x / "walks" / name).read_text())
        pairs = dict(verified(x, name, walks))
        assert pairs == {v: k for k, v in parents.items()}
        assert all(
            pos[a] < pos[b]
            and docs[a]["role"] == "user"
            and docs[b]["role"] == "assistant"
            for a, b in pairs.items()
        )
        qs = [
            question(row["text"])
            for row in json.loads((x / "queries" / name).read_text())["reads"]
        ]
        vocab = set.union(*(q.words for q in qs))
        routes = json.loads((z / "routes" / name).read_text())
        with np.load(previous / "depth" / path) as prior:
            data = {k: prior[k] for a in CONTROLS for k in (a, a + "cost")}
            for k in (
                "ids",
                "eligiblemask",
                "focusedheld",
                "tightheld",
                "peakheld",
                "boundheld",
            ):
                data[k] = prior[k]
        assert data["ids"].tolist() == list(docs)
        with np.load(s / "distinct-evidence-v1/replay/orders" / path) as f:
            orders = f["mention"]
        for arm in arms:
            data[arm] = data["conditional"].copy()
            data[arm + "cost"] = data["conditionalcost"].copy()
            data[arm + "held"] = np.zeros_like(data["conditional"], bool)
            data[arm + "rank"] = np.zeros_like(data["conditional"], np.int32)
        data["roles"] = np.array([SOURCES.index(q.role) for q in qs], dtype=np.int8)
        cache = {}
        stats.update(histories=1, links=len(pairs))
        for i, (q, walk, route, order) in enumerate(
            zip(qs, walks["reads"], routes, orders, strict=True)
        ):
            ctl = data["conditional"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            page = {k for k, j in pos.items() if ctl[j] == 5}
            movable = {k for k in page if k in parents and parents[k] not in groups}
            pinned = {k for k in movable if correction(docs[k]["content"])}
            linked = set(route["Linked"])
            guided = set(route["Guided"])
            assert route["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            assert guided == linked & set(walk["pool"])
            eligible = linked - visible - page
            assert {pos[k] for k in eligible} == set(
                np.flatnonzero(data["eligiblemask"][i])
            )
            paid = int(data["conditionalcost"][i, 4])
            ranks = votes([reader.keys[j] for j in order])
            pool = votes(walk["pool"])
            boost = votes([k for k in walk["pool"] if k in guided])
            base = {k: ranks[parents[k]] + pool.get(k, 0) for k in eligible | movable}
            scored = {}
            for k in base:
                a = parents[k]
                for t in (a, k):
                    if t not in cache:
                        cache[t] = extract(docs[t]["content"], vocab)
                scored[k] = (side(q, cache[a]), side(q, cache[k]))
            stats.update(
                questions=1,
                starts=len(visible),
                eligible=len(eligible),
                guided=len(guided),
                no_link=int(not eligible),
                no_guided=int(not guided),
                no_movable=int(not movable),
                protected=len(pinned),
            )
            stats[q.role] += 1
            for arm in arms:
                policy, rank = (
                    (arm, base)
                    if rerank is None
                    else rerank(arm, (scope, i), eligible, base)
                )
                take, drop, queue, counts = exchange(
                    policy,
                    q.role,
                    scored,
                    eligible,
                    movable,
                    pinned,
                    fees,
                    LIMIT - paid,
                    guided,
                    rank,
                    boost,
                    8000,
                    order=planner(arm, (scope, i), eligible, base, boost, scored)
                    if planner
                    else None,
                )
                assert not set(drop) & pinned and all(
                    parents[k] in visible for k in take
                )
                cost = paid + sum(fees[k] for k in take) - sum(fees[k] for k in drop)
                assert 0 < cost <= LIMIT
                chosen = [pos[k] for k in take]
                data[arm][i, [pos[k] for k in drop]] = 255
                data[arm][i, chosen] = 5
                data[arm + "held"][i, chosen] = True
                data[arm + "cost"][i, 4] = cost
                data[arm + "rank"][i, [pos[k] for k in queue]] = range(
                    1, len(queue) + 1
                )
                totals[arm].update(
                    n=1,
                    empty=int(not queue),
                    qualified=len(queue),
                    queries_changed=int(bool(take)),
                    added=len(take),
                    dropped=len(drop),
                    from_guided=len(guided.intersection(take)),
                    bytes_added=sum(fees[k] for k in take),
                    blocked_cap=counts["cap"],
                    blocked_value=counts["value"],
                    blocked_space=counts["space"],
                )
        np.savez_compressed(dest / path, **data)
    assert stats["questions"] == 2000
    save(out / "routing.csv", [dict(stats)])
    save(out / "moves.csv", [dict(arm=k, **v) for k, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
