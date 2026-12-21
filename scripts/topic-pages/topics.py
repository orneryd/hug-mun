"""Build one exchange index per history. Keep every source distinct."""

import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from horizon import END, fill
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader
from stop_read import DEPTH, PAGE

CAP = "128000"
ARMS = ("wide", "cover", "local", "graph", "spread", "bundle")


def ingest(reader, paths):
    groups = {}
    for u, a in zip(reader.keys, reader.replies, strict=True):
        groups[u] = reader.episode[u]
        if a:
            groups[a] = groups[u]
    edges = defaultdict(set)
    for path in paths:
        for u, v in itertools.pairwise(path):
            if u != v:
                edges[u].add(v)
                edges[v].add(u)
    challenges = defaultdict(set)
    for u, v, _ in reader.links["challenges"]:
        challenges[u].add(v)
        challenges[v].add(u)
    assert (edges.keys() | challenges.keys()) <= reader.episode.keys()
    return {
        "groups": groups,
        "paths": {k: sorted(v) for k, v in edges.items()},
        "challenges": {k: sorted(v) for k, v in challenges.items()},
    }


def first_each(queue, groups, opened):
    represented = {groups[x] for x in opened}
    leaders = []
    rest = []
    for x in queue:
        if x in opened:
            continue
        g = groups[x]
        (rest if g in represented else leaders).append(x)
        represented.add(g)
    return leaders + rest


def queues(rank, fees, index, opened, owners, activity):
    groups = index["groups"]
    best = {}
    for k, p in rank.items():
        best[groups[k]] = min(p, best.get(groups[k], p))
    local = {k: min(p, 2 * best[groups[k]]) for k, p in rank.items()}
    # Only direct links transmit rank. A challenge is evidence to inspect.
    graph = {}
    for k, p in local.items():
        u = owners[k]
        best_path = min((rank[j] for j in index["paths"].get(u, ())), default=p)
        contested = min((rank[j] for j in index["challenges"].get(u, ())), default=p)
        graph[k] = min(p, 2 * best_path, contested)
        if k not in opened:
            activity["path_gain"] += int(2 * best_path < p)
            activity["challenge_gain"] += int(contested < min(p, 2 * best_path))

    def weighted(scores):
        return sorted(rank, key=lambda k: scores[k] * fees[k])

    wide = weighted(rank)
    linked = weighted(graph)
    return {
        "wide": wide,
        "cover": first_each(wide, groups, opened),
        "local": weighted(local),
        "graph": linked,
        "spread": first_each(linked, groups, opened),
        "bundle": sorted(rank, key=lambda k: (best[groups[k]], rank[k])),
    }


def run(s, native, previous, out):
    dest = out / "pages"
    dest.mkdir(parents=True)
    root = out / "index"
    root.mkdir()
    counts = Counter()
    for scope, ts, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        name = scope + ".json"
        _, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        paths = json.loads((native / "returned" / name).read_text())["paths"]
        idx = ingest(r, paths)
        assert idx["groups"].keys() == fees.keys()
        (root / name).write_text(dump(idx))
        counts.update(
            histories=1,
            episodes=len(r.links["episodes"]),
            exchanges=len(r.keys),
            messages=len(docs),
            paths=len(paths),
            path_endpoints=len(idx["paths"]),
            challenges=len(r.links["challenges"]),
        )
        owners = {
            k: u for u, a in zip(r.keys, r.replies, strict=True) for k in (u, a) if k
        }
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            orders = z["mention"]
        base = json.loads((previous / "results" / name).read_text())
        reference = json.loads((previous / "horizon" / name).read_text())
        payload = []
        for seq, prior, control in zip(orders, base, reference, strict=True):
            rank = {
                k: p
                for p, i in enumerate(seq, 1)
                for k in (r.keys[i], r.replies[i])
                if k
            }
            assert rank.keys() == fees.keys()
            seen = set(prior[CAP]["full"]["opened"])
            changes = Counter()
            candidates = queues(rank, fees, idx, seen, owners, changes)
            assert tuple(candidates) == ARMS
            pages = {
                a: fill(q, fees, seen, END - DEPTH, PAGE) for a, q in candidates.items()
            }
            assert pages["wide"] == control[CAP]["wide"]
            counts.update(changes)
            counts.update(
                requests=1,
                no_link_gain=int(not any(changes.values())),
                changed=int(pages["graph"] != pages["local"]),
                unchanged_spread=int(pages["spread"] == pages["wide"]),
            )
            payload.append(pages)
        assert len(payload) == 20
        (dest / name).write_text(dump(payload))
        print(scope, flush=True)
    assert counts["requests"] == 2000
    save(out / "index.csv", [dict(counts)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
