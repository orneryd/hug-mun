"""Order uncapped deliveries without loading reference questions or citation labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from closure import Scope, indexed, named_streams
from contribution import TOKEN, request
from dialogue_pack import chats
from matching import components
from measure import save
from read_review import revision_links, snapshot
from schedule_reads import POLICIES, Group, actions, measure_field, requested, schedule
from selection import verified
from timeline_axes import keywords


def groups_for(bundles, allow, near, terms, stems, goal, index, guided, rank):
    groups = []
    for ids in bundles:
        if not allow[ids[0]]:
            assert not any(allow[k] for k in ids)
            continue
        assert all(allow[k] for k in ids)
        hints = witness = overlap = guide = seed = 0
        for k in ids:
            words, events, values = index[k]
            overlap = max(overlap, len(words & terms))
            guide = max(guide, guided.get(k, 0))
            seed = max(seed, rank.get(k, 0))
            for tags, roles, clear in events:
                if tags & terms:
                    hints |= roles
                    if clear:
                        witness |= roles
            for tags, roles, clear in values:
                if tags & stems:
                    hints |= roles
                    if clear:
                        witness |= roles
        groups.append(
            Group(
                ids,
                2 * overlap + seed,
                guide,
                hints & goal,
                witness & goal,
                any(near[k] for k in ids),
            )
        )
    return groups


def run(s, x, t, p, out):
    dest = out / "order"
    dest.mkdir()
    totals = defaultdict(Counter)
    values = {
        r["scope"]: r["values"]
        for r in map(
            json.loads, (s / "field-observations-v1/final/fields.jsonl").open()
        )
    }
    for history, ts, _ in chats(s, False):
        name = history + ".json"
        fn = history + ".npz"
        reader, docs, parents, frames, groups, fees = snapshot(s, history, ts)
        keys = list(docs)
        pos = {k: i for i, k in enumerate(keys)}
        qs = json.loads((x / "queries" / name).read_text())["reads"]
        walks = json.loads((x / "walks" / name).read_text())
        pairs = verified(x, name, walks)
        assert dict(pairs) == {v: k for k, v in parents.items()}
        revisions, _ = revision_links(reader.keys, reader.episode, docs)
        scope = Scope(docs, pairs, groups, revisions)
        table = indexed(json.loads((t / "streams" / name).read_text()))
        vocab = set().union(*(request(q["text"])[0] for q in qs))
        facts = defaultdict(list)
        for k, lo, hi, unit, val, tags, qual, *tail in values.pop(history):
            assert docs[k]["content"][lo:hi] == tail[-1]
            bits, full = measure_field(unit, val)
            if bits:
                facts[k].append((set(tags), bits, full and not qual))
        index = [
            (
                vocab.intersection(TOKEN.findall(d["content"].lower())),
                actions(d["content"], frames.get(k, ()), vocab),
                facts[k],
            )
            for k, d in docs.items()
        ]
        with np.load(p / "trial/rows" / fn) as data:
            broad = data["broad"]
            near = data["pad4"]
            assert keys == data["ids"].tolist()
        price = np.array([fees[k] for k in keys], dtype=np.int64)
        end = {a: np.zeros(broad.shape, dtype=np.int64) for a in POLICIES}
        meta = []
        common = None
        for i, (q, walk) in enumerate(zip(qs, walks["reads"], strict=True)):
            text = q["text"]
            paths = named_streams(table, text)
            if paths or common is None:
                bundle = sorted(
                    tuple(sorted(pos[k] for k in g))
                    for g in components(scope, paths, set())
                )
                if not paths:
                    common = bundle
            else:
                bundle = common
            goal = requested(text)
            guide = {pos[k]: max(1, 6 - j // 4) for j, k in enumerate(walk["guided"])}
            base = {pos[k]: max(1, 5 - j // 5) for j, k in enumerate(q["base"])}
            items = groups_for(
                bundle,
                broad[i],
                near[i],
                request(text)[0],
                keywords(text),
                goal,
                index,
                guide,
                base,
            )
            amounts = [sum(int(price[k]) for k in g.ids) for g in items]
            total = sum(amounts)
            assert total == price[broad[i]].sum()
            info = [goal, total, len(items)]
            orders = []
            for a in POLICIES:
                order, stop, left, steps = schedule(items, goal, a)
                orders.append(order)
                cost = 0
                stop_bytes = 0
                for j, r in enumerate(order, 1):
                    cost += amounts[r]
                    for k in items[r].ids:
                        end[a][i, k] = cost
                    if j == stop:
                        stop_bytes = cost
                assert cost == total and np.array_equal(end[a][i] > 0, broad[i])
                info.extend((stop_bytes, left, steps))
            meta.append(info)
            totals["all"].update(
                questions=1,
                guided=int(any(g.guided for g in items)),
                paired=int(any(len(g.ids) > 1 for g in items)),
                named=int(bool(paths)),
                roles=int(bool(goal)),
                hints=int(any(g.hints for g in items)),
                no_witness=int(not any(g.witness for g in items)),
                multi_step=int(info[5] > 1),
                changed=int(orders[0] != orders[1]),
                closed=int(info[3] > 0),
            )
        np.savez_compressed(dest / fn, meta=np.array(meta), ids=np.array(keys), **end)
    assert not values
    save(out / "routing.csv", [dict(totals["all"])])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
