"""Rerank unopened replies. Keep every delivered address and the ordinary byte limit."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from examples import NOTES
from incident_cursor import deliver, options
from incident_follow import propose
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader
from read_slot import words
from reports import table
from select_links import validate
from topics import PAGE

ARMS = ("parent", "repeated", "reply", "linked", "delta")


def signal(query, parent, reply, linked):
    """No vote from a term just because it appears in another reply."""
    p = query & parent
    r = query & reply
    return (len(p), len(r & p), len(r), len((r - p) & linked), len(r - p))


def pack(order, fees, cap):
    picked = []
    for k in order:
        if fees[k] <= cap:
            picked.append(k)
            cap -= fees[k]
    return picked


def continue_pages(order, fees, cap):
    """After the matched follow-up, page in sequence. Never split records."""
    pages = []
    left = 0
    lost = []
    for k in order:
        cost = fees[k]
        if cost > cap:
            lost.append(k)
            continue
        if cost > left:
            pages.append([])
            left = cap
        pages[-1].append(k)
        left -= cost
    return pages, lost


def select(packet, rank, fees, parent, terms, linked, q, stats):
    first = set(packet["first"])
    more = {a: packet["more"][a] for a in ("ordinary", "direct")}
    limit = sum(fees[k] for k in more["ordinary"])
    assert limit <= PAGE
    queue = sorted((k for k in rank if k not in first), key=lambda k: rank[k] * fees[k])
    assert pack(queue, fees, PAGE) == more["ordinary"]
    front = set(more["direct"])
    order = more["direct"] + [k for k in queue if k not in front]
    assert pack(order, fees, limit) == more["direct"]
    scores = {
        k: signal(q, terms[parent[k]], terms[k], linked[k])
        for k in order
        if k in parent and parent[k] in first
    }
    stats.update(questions=1, eligible=len(scores))
    tails = {}
    for i, arm in enumerate(ARMS):
        sortkey = {k: v[i] for k, v in scores.items() if v[i]}
        ranked = sorted(order, key=lambda k: -sortkey.get(k, 0)) if sortkey else order
        xs = pack(ranked, fees, limit)
        assert sum(fees[k] for k in xs) <= limit
        stats.update(
            {
                arm + "_no_vote": int(not sortkey),
                arm + "_changed_set": int(set(xs) != front),
            }
        )
        more[arm] = xs
        if arm == "delta":
            tails[arm] = ranked
    tails["direct"] = order
    remaining = {}
    for a, o in tails.items():
        used = first.union(more[a])
        pages, lost = continue_pages((k for k in o if k not in used), fees, PAGE)
        assert len(used) + sum(map(len, pages)) + len(lost) == len(rank)
        remaining[a] = [pages, lost]
    return {"first": packet["first"], "more": more}, remaining


def run(s, native, linkrun, control, out):
    stats = Counter()
    for d in ("pages", "tail"):
        (out / d).mkdir(parents=True)
    for scope, turns, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(turns)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        terms = {k: words(t["content"]) for k, t in docs.items()}
        parent = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        links = json.loads((linkrun / "links" / name).read_text())
        validate(
            json.loads((linkrun / "proposals" / name).read_text()), links, parent, docs
        )
        linked = {
            a: set().union(
                *(
                    words(docs[a]["content"][x:y])
                    for u, _, _, x, y, _, remote in rows
                    if not remote and parent[a] == u
                )
            )
            for a, rows in links.items()
        }
        packets = json.loads((control / "pages" / name).read_text())
        questions = json.loads((native / "input" / name).read_text())["questions"]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        results = []
        tails = []
        for packet, seq, q in zip(packets, ranks, questions, strict=True):
            rank = {
                k: i
                for i, j in enumerate(seq, 1)
                for k in (r.keys[j], r.replies[j])
                if k
            }
            assert fees.keys() == rank.keys()
            result, remaining = select(
                packet, rank, fees, parent, terms, linked, words(q["text"]), stats
            )
            results.append(result)
            tails.append(remaining)
        (out / "pages" / name).write_text(dump(results))
        (out / "tail" / name).write_text(dump(tails))
    save(out / "activity.csv", [dict(stats)])
    incidents(native, linkrun, control, out)


def incidents(native, linkrun, control, out):
    with (linkrun / "report_activity.csv").open() as f:
        (item,) = csv.DictReader(f)
    assert (
        item["requests"] == "54" and item["request_parts"] == item["link_count"] == "0"
    )
    original = {
        (r["stage"], r["source"]): r
        for r in json.loads((control / "incidents.json").read_text())
        if r["arm"] == "ordinary"
    }
    raw = table(NOTES / "reports.csv")
    result = []
    for case in propose(native):
        base = original.pop((case["stage"], case["source"]))
        assert base["decision"] is None
        opts = options(case)
        assert all(opts[k] == v for k, v in base["links"].items())
        for a in ("ordinary", "direct", *ARMS):
            result.append({**base, "arm": a})
        data, _ = deliver(raw, case, 10**7, "local")
        fees = {json.loads(line)[0][0]: len(line) + 1 for line in data.splitlines()[1:]}
        assert fees.keys() == opts.keys()
        todo = [k for k in fees if k not in base["links"]]
        pages, lost = (
            continue_pages(todo, fees, 512) if not base["overflow"] else ([], todo)
        )
        assert not lost or base["overflow"] or all(fees[k] > 512 for k in lost)
        seen = dict(base["links"])
        cost = base["bytes"]
        for j, page in enumerate(pages, 1):
            seen.update({k: opts[k] for k in page})
            cost += sum(fees[k] for k in page)
            result.append(
                {**base, "arm": "next" + str(j), "links": dict(seen), "bytes": cost}
            )
        result.append({**base, "arm": "exhausted", "links": seen, "bytes": cost})
    assert not original
    (out / "incidents.json").write_text(dump(result))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
