"""Reprice a provisional final page before committing it. No citation labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from continue_paths import parents_first
from dialogue_pack import chats
from follow_role import gather, priorities
from index_events import Index
from measure import save
from owner_rank import correction
from preference import LIMIT, preference, stream
from protect import votes
from read_review import snapshot
from reply_paths import baseline, ranked
from scope_binding import extract
from second_read import load
from selection import verified

ARMS = ("early", "late_both", "reply_only", "blind", "no_vote")
BASE = ("reports", "ordinary", "conditional", "tight", "targeted")


def protect(planned, parents, pairs, groups, held, corrected):
    return {
        k
        for k in planned
        if k in held
        or k in corrected
        or parents.get(k, k) in groups
        or parents.get(k) in planned
        or pairs.get(k) in planned
    }


def buy(queue, visible, planned, pins, tail, fees, groups, parents, paid, late=False):
    assert pins <= planned and not visible & planned and 0 < paid <= LIMIT
    for k in queue:
        assert k not in visible | planned
        need = ({k} | set(groups.get(parents.get(k, k), ()))) - visible
        if sum(fees[u] for u in need) > 2000:
            continue
        if late:
            subset = sorted(planned) + [k]
        else:
            subset = sorted(pins) + [k] + [u for u in tail if u in planned] + tail
        pages, bills = stream(subset, fees, groups, parents, visible, 1)
        got = set(pages[0])
        assert len(got) == len(pages[0]) and not got & visible and bills[0] <= LIMIT
        if not need <= got or not pins <= got or (late and not planned <= got):
            continue
        return k, got, bills[0]
    return None, planned, paid


def run(s, t, w, x, z, prior, src, prev, out):
    dest = out / "depth"
    dest.mkdir()
    questions = load(prior / "questions.json")
    stats = Counter()
    outcomes = defaultdict(Counter)
    trace = []
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        name = scope + ".json"
        file = scope + ".npz"
        walks = load(x / "walks" / name)
        pairs = dict(verified(x, name, walks))
        assert pairs == {v: k for k, v in parents.items()}
        routes = load(z / "routes" / name)
        qs = questions[scope]
        assert [q for q, _ in qs] == [
            r["text"] for r in load(x / "queries" / name)["reads"]
        ]
        index = Index(docs, {**spans, **load(src / "frames" / name)})
        corrected = {k for k, v in docs.items() if correction(v["content"])}
        with np.load(prev / "trial/depth" / file) as d:
            data = {k: d[k] for a in BASE for k in (a, a + "cost")}
            data.update(
                {k: d[k] for k in ("ids", "eligiblemask", "tightheld", "targetedheld")}
            )
        assert list(docs) == data["ids"].tolist()
        with np.load(s / "distinct-evidence-v1/replay/orders" / file) as d:
            orders = d["mention"]
        for a in ARMS:
            data[a] = data["tight"].copy()
            data[a + "cost"] = data["tightcost"].copy()
            data[a + "held"] = np.zeros_like(data[a], bool)
        for i, (q, walk, route, order) in enumerate(
            zip(qs, walks["reads"], routes, orders, strict=True)
        ):
            ctl = data["tight"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            planned = {k for k, j in pos.items() if ctl[j] == 5}
            shown = visible | planned
            ids = [reader.keys[j] for j in order]
            linked = set(route["Linked"])
            assert route["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            guided = set(route["Guided"])
            assert guided == linked.intersection(walk["pool"])
            replies = {k for k in linked - shown if data["eligiblemask"][i, pos[k]]}
            users = set(ids) - shown
            assert users <= docs.keys() and not users & parents.keys()
            eligible = users | replies
            paid = int(data["tightcost"][i, 4])
            counts, hits = gather(index, extract(*q), visible, eligible, pos, len(docs))
            assert hits.keys() <= eligible
            stats.update(counts)
            stats.update(
                questions=1,
                active=int(bool(hits)),
                eligible=len(eligible),
                reports=len(users),
                replies=len(replies),
                no_eligible=int(not eligible),
                no_link=int(not replies),
                no_guided_reply=int(not guided & replies),
                no_match=int(not hits),
                candidates=len(hits),
                user_hits=len(hits.keys() & users),
                reply_hits=len(hits.keys() & replies),
            )
            record = {"scope": scope, "i": i, "hits": hits, "choices": {}}
            trace.append(record)
            if not hits:
                continue
            ranks = votes(ids)
            pool = votes(walk["pool"])
            assert set(walk["guided"]) <= pool.keys()
            boost = votes([k for k in walk["pool"] if k in guided])
            prior_guided = set(walk["guided"])
            upstream = votes([k for k in walk["pool"] if k in prior_guided])
            base = {
                k: ranks[parents.get(k, k)] + pool.get(pairs.get(k, k), 0)
                for k in eligible
            }
            bonus = {
                k: upstream.get(pairs.get(k), 0) if k in users else boost.get(k, 0)
                for k in eligible
            }
            hot = priorities(hits, base, bonus)
            queues = {
                "early": hot,
                "late_both": hot,
                "reply_only": [k for k in hot if k in replies],
                "no_vote": priorities(hits, base, {}),
                "blind": sorted(eligible, key=lambda k: (-base[k] - bonus[k], k)),
            }
            zero = {k for k in visible if ctl[pos[k]] == 0}
            normal = ranked(baseline(ids, pairs, fees, zero), set())
            front = parents_first(ids, pairs, visible, fees, walk, preference(q[0]))[
                "conditional"
            ]
            tail = list(dict.fromkeys(k for k in front + normal if k not in visible))
            assert planned <= set(tail)
            pins = protect(
                planned,
                parents,
                pairs,
                groups,
                {k for k in planned if data["tightheld"][i, pos[k]]},
                corrected,
            )
            for a in ARMS:
                queue = queues[a]
                k, got, bill = buy(
                    queue,
                    visible,
                    planned,
                    pins,
                    tail,
                    fees,
                    groups,
                    parents,
                    paid,
                    a == "late_both",
                )
                more = got - planned
                lost = planned - got
                assert not lost & pins and got <= docs.keys()
                record["choices"][a] = [k, sorted(more), sorted(lost)]
                outcomes[a].update(
                    triggered=1,
                    no_offer=int(not queue),
                    fallback=int(k is None),
                    purchased=int(bool(k)),
                    guided=int(bool(bonus.get(k))),
                    user=int(k in users),
                    reply=int(k in replies),
                    reserved_bytes=fees[k] if k else 0,
                    added=len(more),
                    removed=len(lost),
                    removed_users=len(lost - parents.keys()),
                    protected=len(pins),
                    cost_delta=bill - paid,
                )
                if not k:
                    continue
                data[a][i, [pos[u] for u in lost]] = 255
                data[a][i, [pos[u] for u in more]] = 5
                data[a + "held"][i, pos[k]] = True
                data[a + "cost"][i, 4] = bill
        np.savez_compressed(dest / file, **data)
        del index
        if len(trace) % 200 == 0:
            print("selected", len(trace), flush=True)
    assert stats["questions"] == 2000
    save(out / "paths.csv", [dict(stats)])
    save(out / "bought.csv", [dict(arm=k, **v) for k, v in outcomes.items()])
    (out / "trace.json").write_text(json.dumps(trace, sort_keys=True))
    from report_roles import fiction_trial

    fiction_trial(s, t, w, x, z, questions["fiction"], out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
