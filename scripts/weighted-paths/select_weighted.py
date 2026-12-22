"""Reprice a provisional final page before committing it. No citation labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from continue_paths import parents_first
from dialogue_pack import chats
from facets import AXES, Postings, features, graph
from measure import save
from owner_rank import correction
from preference import preference
from protect import votes
from read_review import snapshot
from reply_paths import baseline, ranked
from reserve_roles import buy, protect
from second_read import load
from selection import verified
from weighting import ARMS, ORDER, exposed, ranked_paths, veto

BASE = ("reports", "ordinary", "conditional", "tight", "intersect", "union")


def run(s, t, w, x, z, prior, timelines, prev, out):
    dest = out / "depth"
    dest.mkdir()
    questions = load(prior / "questions.json")
    parsed = load(prev / "clues.json")
    stats = Counter()
    channels = defaultdict(Counter)
    outcomes = defaultdict(Counter)
    trace = []
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, _spans, groups, fees = snapshot(s, scope, ts)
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
        queries = [features(text, parsed[text]) for text, _ in qs]
        index = Postings({k: v["content"] for k, v in docs.items()}, queries)
        links = graph(index.scope, pairs.items(), load(timelines / "streams" / name))
        corrected = {k for k, v in docs.items() if correction(v["content"])}
        with np.load(prev / "trial/depth" / file) as d:
            data = {k: d[k] for a in BASE for k in (a, a + "cost")}
            data.update(
                {
                    k: d[k]
                    for k in (
                        "ids",
                        "eligiblemask",
                        "tightheld",
                        "intersectheld",
                        "unionheld",
                        "unionoffers",
                    )
                }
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
            ranks = votes(ids)
            pool = votes(walk["pool"])
            assert set(walk["guided"]) <= pool.keys()
            boost = votes([k for k in walk["pool"] if k in guided])
            prior_guided = set(walk["guided"])
            upstream = votes([k for k in walk["pool"] if k in prior_guided])
            base = {
                k: ranks[parents.get(k, k)] + pool.get(pairs.get(k, k), 0)
                for k in eligible | planned
            }
            bonus = {
                k: upstream.get(pairs.get(k), 0)
                if k not in parents
                else boost.get(k, 0)
                for k in eligible | planned
            }
            queues, witness, local, counts = ranked_paths(
                index, queries[i], visible, eligible, links, base, bonus
            )
            types = set(queries[i][0].values())
            for axis in AXES:
                channels[axis].update(
                    questions=1,
                    asked=int(axis in types),
                    reachable=int(counts[axis] > 0),
                    postings=counts[axis],
                )
            assert len(witness) == int(data["unionoffers"][i].sum())
            assert all(data["unionoffers"][i, pos[k]] for k in witness)
            matched = exposed(index, queries[i], planned)
            votes_all = {k: base[k] + bonus[k] for k in eligible | planned}
            stats.update(
                questions=1,
                eligible=len(eligible),
                offered=len(witness),
                no_offer=int(not witness),
                no_guided=int(not any(bonus[k] for k in eligible)),
                no_link=int(not replies),
                protected_words=len(matched),
                two_types=int(len(types) >= 2),
                order_changed=int(queues["weighted"] != queues["union"]),
            )
            record = {"scope": scope, "i": i, "choices": {}}
            trace.append(record)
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
            proposals = {
                o: buy(queue, visible, planned, pins, tail, fees, groups, parents, paid)
                for o, queue in queues.items()
            }
            ref, prior_page, prior_bill = proposals["union"]
            assert prior_page == {k for k, j in pos.items() if data["union"][i, j] == 5}
            assert prior_bill == int(data["unioncost"][i, 4])
            assert {k for k, j in pos.items() if data["unionheld"][i, j]} == (
                {ref} if ref else set()
            )
            stats.update(changed_purchase=int(ref != proposals["weighted"][0]))
            for a in ARMS:
                o = ORDER[a]
                k, got, bill = proposals[o]
                weight_votes = base if o == "no_vote" else votes_all
                reason = veto(a, k, planned - got, matched, weight_votes)
                record["choices"][a] = [k, reason, sorted(planned - got)]
                proposed = bool(k)
                if reason:
                    k, got, bill = None, planned, paid
                more = got - planned
                lost = planned - got
                assert not lost & pins and got <= docs.keys()
                if a != "weighted":
                    assert not lost & matched
                    assert not lost or weight_votes[k] > sum(
                        weight_votes[u] for u in lost
                    )
                assert a != "strict" or not lost
                proof = local if o in ("rare", "local") else witness
                path = proof[k][4] if k else None
                if a == "guarded" and k:
                    record["witness"] = proof[k]
                    assert proof[k][5] == k or proof[k][5] in visible
                outcomes[a].update(
                    questions=1,
                    proposed=int(proposed),
                    blocked_overlap=int(reason == "overlap"),
                    blocked_rank=int(reason == "votes"),
                    blocked_absolute=int(reason == "absolute"),
                    fallback=int(not k),
                    purchased=int(bool(k)),
                    user=int(k in users),
                    reply=int(k in replies),
                    guided=int(bool(bonus.get(k)) and o != "no_vote"),
                    local_hit=int(path == "local"),
                    pair_hit=int(path == "pair"),
                    chain_hit=int(path == "timeline"),
                    single=int(bool(k) and proof[k][0] == 1),
                    added=len(more),
                    removed=len(lost),
                    removed_matching=len(lost & matched),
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
    save(out / "channels.csv", [dict(axis=a, **v) for a, v in channels.items()])
    save(out / "paths.csv", [dict(stats)])
    save(out / "bought.csv", [dict(arm=k, **v) for k, v in outcomes.items()])
    (out / "trace.json").write_text(json.dumps(trace, sort_keys=True))
    from weighted_reports import fiction_trial

    fiction_trial(s, t, w, x, z, timelines, parsed, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
