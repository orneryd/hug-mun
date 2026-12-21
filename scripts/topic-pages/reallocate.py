"""Redistribute only response bytes within each already delivered page."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from inventory import addresses
from pack_source import dump
from page import Reader
from read_slot import words
from reports import table
from select_reply import share, weights

from topics import CAP, END, PAGE

POLICIES = ("wide", "size", "position", "root", "match", "near")
RATES = (10, 25, 50, 100)


def priorities(rank, fees, hits, query, group):
    idf = weights(query, hits)
    total = math.fsum(idf.values())
    best = defaultdict(float)
    score = {}
    for k in rank:
        score[k] = share(hits[k], idf, total)
        best[group[k]] = max(best[group[k]], score[k])
    root = {k: r * math.sqrt(fees[k]) for k, r in rank.items()}
    return {
        "size": sorted(rank, key=lambda k: rank[k] * fees[k]),
        "position": list(rank),
        "root": sorted(rank, key=root.get),
        "match": sorted(rank, key=lambda k: root[k] / (1 + 9 * score[k])),
        "near": sorted(
            rank, key=lambda k: root[k] / (1 + 9 * max(score[k], best[group[k]] / 2))
        ),
    }


def restrict(pages, fees, amount):
    limited = []
    for page in pages:
        limited.append([])
        for k in page:
            if fees[k] > amount:
                return limited
            limited[-1].append(k)
            amount -= fees[k]
    return limited


def pack(order, fees, rooms):
    more = [[] for _ in rooms]
    remaining = rooms.copy()
    # Earlier nonfits remain too large for a page as it fills.
    for k in order:
        fee = fees[k]
        for i, left in enumerate(remaining):
            if fee <= left:
                more[i].append(k)
                remaining[i] -= fee
                break
    return more


def reallocate(pages, fees, orders, total):
    candidates = set(orders["size"])
    assert all(
        len(q) == len(candidates) and set(q) == candidates for q in orders.values()
    )
    for rate in RATES:
        partial = restrict(pages, fees, total * rate // 100)
        fixed = [[k for k in page if k not in candidates] for page in partial]
        old = [[k for k in page if k in candidates] for page in partial]
        rooms = [sum(fees[k] for k in replies) for replies in old]
        full = sum(map(len, old)) == len(candidates)
        result = {"wide": old}
        for arm, queue in orders.items():
            result[arm] = old if full else pack(queue, fees, rooms)
        yield rate, fixed, rooms, result


def prefix(r):
    return [r["first"]["opened"]] + [p["more"] for p in r["ordinary"] if "more" in p]


def scan(s, native, prior, main, out):
    root = out / "pages"
    root.mkdir(parents=True)
    (out / "index").symlink_to(main / "index", target_is_directory=True)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        reader = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        idx = json.loads((main / "index" / name).read_text())["groups"]
        questions = json.loads((native / "input" / name).read_text())["questions"]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            orders = z["mention"]
        traces = json.loads((prior / "traces" / name).read_text())
        pages = json.loads((main / "pages" / name).read_text())
        queries = [words(q["text"]) for q in questions]
        vocabulary = set.union(set(), *queries)
        terms = {a: vocabulary & words(docs[a]["content"]) for a in reader.replies if a}
        result = []
        for trace, series, seq, query in zip(
            traces, pages, orders, queries, strict=True
        ):
            base = prefix(trace[CAP]) + series["wide"]
            assert len(base) == END + 1
            assert all(
                sum(fees[k] for k in page) <= (int(CAP) if i == 0 else PAGE)
                for i, page in enumerate(base)
            )
            rank = {
                reader.replies[i]: j for j, i in enumerate(seq, 1) if reader.replies[i]
            }
            hits = {k: terms[k] & query for k in rank}
            queues = priorities(rank, fees, hits, query, idx)
            runs = {a: {} for a in POLICIES}
            for rate, fixed, rooms, selection in reallocate(
                base, fees, queues, sum(fees.values())
            ):
                for a, chunk in selection.items():
                    runs[a][rate] = chunk
            result.append(runs)
        (root / name).write_text(dump(result))
        print(scope, flush=True)
    incidents(native, out)


def incidents(native, out, *, ranker=None):
    raw = table(NOTES / "reports.csv")
    rows = []
    for case in propose(native):
        src = case["source"]
        links = options(case)
        data, _ = deliver(raw, case, 10**7, "local")
        fees = {src: len(wire(json.loads(data.splitlines()[0])))}
        for line in data.splitlines()[1:]:
            item = json.loads(line)
            k = item[0][0]
            assert item[1:] == links[k]
            fees[k] = len(wire(item))
        rank = {k: i for i, k in enumerate(fees) if i}
        if ranker is not None:
            orders = ranker(raw, case, rank, fees, links)
        else:
            groups = {k: tuple(map(bool, links[k])) for k in rank}
            query = words(raw[src]["text"])
            orders = priorities(
                rank,
                fees,
                {k: words(raw[k]["text"]) & query for k in rank},
                query,
                groups,
            )
        pages = pack(list(rank), fees, [1024 - fees[src]] + [512] * 4)
        pages[0].insert(0, src)
        assert sum(map(len, pages)) == len(fees)
        for rate, fixed, rooms, selection in reallocate(
            pages, fees, orders, sum(fees.values())
        ):
            for arm, replies in selection.items():
                got = {}
                cost = 0
                for room, keep, more in zip(rooms, fixed, replies, strict=True):
                    assert sum(fees[k] for k in more) <= room
                    cost += sum(fees[k] for k in keep + more)
                    for k in more:
                        assert k not in got and fixed[0] == [src]
                        got[k] = links[k]
                rows.append(
                    {
                        "stage": case["stage"],
                        "source": src,
                        "arm": arm,
                        "cap": rate,
                        "overflow": not fixed[0],
                        "bytes": cost,
                        "decision": None,
                        "links": got,
                    }
                )
    (out / "incidents.json").write_text(dump(rows))


if __name__ == "__main__":
    scan(*map(Path, sys.argv[1:]))
