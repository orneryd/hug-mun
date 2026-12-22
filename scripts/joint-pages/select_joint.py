"""Reprice a provisional final page before committing it. No citation labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from facets import Postings, features, graph
from measure import save
from owner_rank import correction
from packing import POLICIES, Offer, Pages, protections
from protect import votes
from read_review import snapshot
from reserve_roles import protect
from score_speakers import HEADER
from second_read import load
from selection import verified
from weighting import exposed, ranked_paths

ARMS = tuple(POLICIES)
BASE = ("reports", "ordinary", "conditional", "tight", "guarded", "strict")


def run(s, t, w, x, z, prior, timelines, prev, weighted, out):
    dest = out / "depth"
    dest.mkdir()
    questions = load(prior / "questions.json")
    parsed = load(prev / "clues.json")
    stats = Counter()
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
        with np.load(weighted / "trial/depth" / file) as d:
            data = {k: d[k] for a in BASE for k in (a, a + "cost")}
            data.update(
                {
                    k: d[k]
                    for k in (
                        "ids",
                        "eligiblemask",
                        "tightheld",
                        "guardedheld",
                        "strictheld",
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
            left = {k for k in visible if ctl[pos[k]] == 4}
            old = left | planned
            ranks = votes(ids)
            pool = votes(walk["pool"])
            assert set(walk["guided"]) <= pool.keys()
            boost = votes([k for k in walk["pool"] if k in guided])
            prior_guided = set(walk["guided"])
            upstream = votes([k for k in walk["pool"] if k in prior_guided])
            base = {
                k: ranks[parents.get(k, k)] + pool.get(pairs.get(k, k), 0)
                for k in eligible | old
            }
            bonus = {
                k: upstream.get(pairs.get(k), 0)
                if k not in parents
                else boost.get(k, 0)
                for k in eligible | old
            }
            queues, witness, _local, _counts = ranked_paths(
                index, queries[i], visible, eligible, links, base, bonus
            )
            assert len(witness) == int(data["unionoffers"][i].sum())
            assert all(data["unionoffers"][i, pos[k]] for k in witness)
            costs = tuple(int(n) for n in data["tightcost"][i, 3:])
            headers = tuple(
                cost - sum(fees[k] for k in p)
                for cost, p in zip(costs, (left, planned), strict=True)
            )
            assert all(h in HEADER[:2] for h in headers)
            matched = exposed(index, queries[i], old)
            fixed = protect(
                old,
                parents,
                pairs,
                groups,
                {k for k in old if data["tightheld"][i, pos[k]]},
                corrected,
            )
            connected = protections(shown, old, links)
            pages = Pages(
                left, planned, fees, headers, 32000, fixed, fixed | matched, connected
            )
            score = {k: base[k] + bonus[k] for k in base}
            options = {}
            for k, v in witness.items():
                group = groups.get(parents.get(k, k), ())
                check = set(group) | {k}
                if sum(fees[u] for u in check - visible) > 2000:
                    continue
                anchor = set(group) & shown
                if k in parents:
                    anchor.add(parents[k])
                if v[4] != "local":
                    anchor.add(v[5])
                assert anchor <= shown
                options[k] = Offer(
                    k,
                    frozenset(check - shown),
                    frozenset(anchor),
                    HEADER[1] if group else headers[1],
                )
            order = {
                o: [options[k] for k in queues[o] if k in options]
                for o in ("weighted", "no_vote")
            }
            stats.update(
                questions=1,
                offered=len(witness),
                affordable=len(options),
                no_offer=int(not witness),
                no_fit=int(not options),
                no_link=int(not replies),
                no_guided=int(not any(bonus[k] for k in eligible)),
                pair_protected=len(connected["pair"]),
                chain_protected=len(connected["timeline"]),
                extra_protected=len(
                    (connected["pair"] | connected["timeline"]) - (fixed | matched)
                ),
            )
            record = {"scope": scope, "i": i, "choices": {}}
            trace.append(record)
            for a in ARMS:
                skip = a == "no_guide"
                k, l, r, bill = pages.pack(
                    order["no_vote" if skip else "weighted"], base if skip else score, a
                )
                more = (l | r) - old
                lost = old - (l | r)
                moved = (l ^ left) - lost
                assert len(lost) <= 1 and not lost & (fixed | matched)
                if k:
                    assert options[k].anchors <= shown - lost
                    if k in parents:
                        assert parents[k] in visible - left | l
                    if witness[k][4] != "local":
                        assert witness[k][5] in visible - left | l
                if a == "joint":
                    assert not lost & (connected["pair"] | connected["timeline"])
                record["choices"][a] = [k, sorted(moved), sorted(lost)]
                kind = witness[k][4] if k else None
                outcomes[a].update(
                    questions=1,
                    added=len(more),
                    chosen=int(bool(k)),
                    swaps=int(bool(lost)),
                    fallback=int(not k),
                    repacked=int(bool(moved)),
                    moved=len(moved),
                    guided=int(not skip and bool(bonus.get(k))),
                    local=int(kind == "local"),
                    pair=int(kind == "pair"),
                    chain=int(kind == "timeline"),
                    user=int(k in users),
                    reply=int(k in replies),
                    cost_delta=sum(bill) - sum(costs),
                )
                if not k:
                    continue
                data[a][i, [pos[u] for u in lost]] = 255
                data[a][i, [pos[u] for u in l]] = 4
                data[a][i, [pos[u] for u in r]] = 5
                data[a + "held"][i, pos[k]] = True
                data[a + "cost"][i, 3:] = bill
            pages.split.cache_clear()
        np.savez_compressed(dest / file, **data)
        del index
        if len(trace) % 200 == 0:
            print("selected", len(trace), flush=True)
    assert stats["questions"] == 2000
    save(out / "paths.csv", [dict(stats)])
    save(out / "packing.csv", [dict(arm=k, **v) for k, v in outcomes.items()])
    (out / "trace.json").write_text(json.dumps(trace, sort_keys=True))
    from joint_reports import fiction_trial

    fiction_trial(s, t, w, x, z, timelines, parsed, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
