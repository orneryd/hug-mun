"""Read the same initial records for each policy. Grade later in another process."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader

from review import (
    ARMS,
    components,
    inspect,
    join,
    plan,
    required,
    restore,
    revision_links,
)


def snapshot(s, scope, ts):
    root = s / "action-rows-v1/replay"
    r = Reader(s / "chain-reader-v1/final/chains", scope)
    _, docs = addresses(ts)
    parents = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
    actions = json.loads((root / "spans" / (scope + ".json")).read_text())["spans"]
    graph = json.loads((root / "disputes.json").read_text())[scope]
    groups = components(graph)
    fees = {}
    for k, t in docs.items():
        row = [k, t["role"], t["time_anchor"], t["content"]]
        if targets := graph.get(parents.get(k, k)):
            row += ["review", targets]
        fees[k] = len(wire(row))
    return r, docs, parents, actions, groups, fees


def run(s, prior, out, native):
    walks = {cap: Counter() for cap in LIMITS}
    dest = out / "pages"
    dest.mkdir(parents=True)
    totals = Counter()
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r, docs, parents, actions, groups, fees = snapshot(s, scope, ts)
        links, n = revision_links(r.keys, r.episode, docs)
        totals.update(
            histories=1,
            components=len(set(groups.values())),
            endpoints=len(groups),
            cue_reports=n,
            candidate_pairs=sum(map(len, links.values())) // 2,
        )
        base = json.loads((prior / "results" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        path = native / "walks" / name
        trace = json.loads(path.read_text()) if path.exists() else {}
        replies = dict(zip(r.keys, r.replies, strict=True))
        packets = []
        for packet, seq in zip(base, ranks, strict=True):
            rank = {
                k: i for i, j in enumerate(seq) for k in (r.keys[j], r.replies[j]) if k
            }
            assert rank.keys() == docs.keys()
            result = {}
            for cap in LIMITS:
                first = packet[str(cap)]["notice"]
                state = inspect(first, parents, groups, links, docs, actions)
                result_walk = trace.pop(f"{len(packets)}/{cap}", None)
                assert bool(state[2]) == bool(result_walk)
                preferred = []
                if result_walk:
                    starts = result_walk["starts"]
                    visible = [parents.get(k, k) for k, _, _ in first]
                    assert (
                        starts
                        == list(dict.fromkeys(k for k in visible if k in groups))[:4]
                    )
                    neighbors = result_walk["neighbors"]
                    held = required(starts + neighbors, parents, groups)
                    assert set(result_walk["held"]) == {k for c in held for k in c}
                    preferred = [k for u in neighbors for k in (u, replies[u]) if k]
                patches = {}
                for k, span in state[0].items():
                    text = docs[k]["content"]
                    blob = restore([k, None, None, text], span)
                    assert join(k, span, text[slice(*span)], json.loads(blob)) == text
                    patches[k] = len(blob)
                result[cap] = {
                    a: plan(
                        state,
                        rank,
                        parents,
                        groups,
                        fees,
                        patches,
                        a,
                        promote=preferred,
                    )
                    for a in ARMS
                }
                current = result[cap]
                a, b = (current[arm]["more"] for arm in ("guided", "disputes"))
                walks[cap].update(
                    questions=1,
                    eligible=int(bool(result_walk)),
                    empty=int(bool(result_walk) and not preferred),
                    starts=len(result_walk["starts"]) if result_walk else 0,
                    reached=len(result_walk["neighbors"]) if result_walk else 0,
                    changed_order=int(a != b),
                    changed_set=int(set(a) != set(b)),
                )
            packets.append(result)
        assert not trace
        (dest / name).write_text(dump([links, packets]))
    save(out / "walks.csv", [dict(cap=c, **v) for c, v in walks.items()])
    save(out / "index.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
