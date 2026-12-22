"""Bind the prior dynamic trace to native, source-backed predicate streams."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from bind_event import checkpoints
from closure import Scope, indexed, named_streams
from dialogue_pack import chats
from read_review import revision_links, snapshot
from review import CUE
from selection import verified


def load(path):
    return json.loads(path.read_text())


def run(s, b, native, x, t, out):
    plans = load(native / "plans.json")
    values = {
        r["scope"]: r["values"]
        for r in map(
            json.loads, (s / "field-observations-v1/final/fields.jsonl").open()
        )
    }
    for name, ts, _ in chats(s, False):
        file = name + ".json"
        reader, docs, parents, frames, groups, fees = snapshot(s, name, ts)
        with np.load(b / "trial/order" / (name + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            ranks = z["dynamic"]
            meta = z["meta"]
        qs = load(x / "queries" / file)["reads"]
        pairs = verified(x, file, load(x / "walks" / file))
        assert dict(pairs) == {u: r for r, u in parents.items()}
        links, _ = revision_links(reader.keys, reader.episode, docs)
        alerts = (
            set(links)
            | set(groups)
            | {k for k in reader.keys if CUE.search(docs[k]["content"])}
        )
        scope = Scope(docs, pairs, groups, links)
        timelines = indexed(load(t / "streams" / file))
        stream = {
            g["form"]: g["ids"]
            for g in load(native / "streams" / file)
            if g["role"] == "action"
        }
        expected = defaultdict(list)
        verbs = {a for plan in plans[name] for a, _, _ in plan}
        for k in reader.keys:
            for a in {r[4].casefold() for r in frames[k]} & verbs:
                expected[a].append(k)
        assert stream == dict(expected)
        fields = defaultdict(list)
        for k, l, r, u, v, _, qual, *rest in values.pop(name):
            assert docs[k]["content"][l:r] == rest[-1]
            fields[k].append((l, r, u, v, qual))
        rows = []
        for plan, q, prices, info in zip(plans[name], qs, ranks, meta, strict=True):
            at = dict(zip(docs, prices.tolist(), strict=True))
            goal, total, _, first = map(int, info[:4])
            stop, members, reason = checkpoints(
                first, plan, goal, stream, docs, frames, fields, at, alerts
            )
            outside = {k for k in members if not at[k]}
            extra = set()
            if outside:
                more, _ = scope.expand(outside, named_streams(timelines, q["text"]))
                extra = {k for k in more if not at[k]}
            rows.append(
                {
                    "stop": stop,
                    "reason": reason,
                    "members": len(members),
                    "outside": len(outside),
                    "total": total,
                    "extra": sorted(extra),
                    "charge": sum(fees[k] for k in extra),
                }
            )
        (out / "events" / file).write_text(json.dumps(rows))
    assert not values


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
