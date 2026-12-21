"""Bridge from a requested part to a reply part without asserting a fact."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader
from read_slot import words
from reallocate import incidents, prefix, reallocate
from select_reply import share
from topics import CAP, END, PAGE

from align import align, parts

ARMS = ("wide", "size", "parent", "direct", "extended")


EXTRA = (*ARMS, "passage")


def postings(requests, links, owners, reply_text=None):
    # Each row is one local assertion pair. Terms from different pairs
    # never accumulate into a single score.
    index = defaultdict(list)
    for a, u in owners.items():
        for j, (_, _, terms) in enumerate(requests.get(u, ())):
            for term in terms:
                index[term].append((a, 0, j))
        for j, (_, _, _, l, h, terms, earlier) in enumerate(links[a]):
            for term in terms:
                index[term].append((a, 2 if earlier else 1, j))
            if reply_text is not None:
                for term in words(reply_text[a][l:h]):
                    index[term].append((a, 3, j))
    return index


def orders(rank, fees, idx, query, counts, *, expanded=False):
    # Use the same inverse frequencies across all arms.
    matched = defaultdict(set)
    df = Counter()
    for term in sorted(query):
        records = idx.get(term, ())
        df[term] = len({row[0] for row in records if row[1] != 3})
        for row in records:
            matched[row].add(term)
    idf = {t: 1 + math.log((1 + len(rank)) / (1 + df[t])) for t in sorted(query)}
    total = math.fsum(idf.values())
    votes = [{}, {}, {}, {}]
    for (a, kind, _), terms in matched.items():
        votes[kind][a] = max(votes[kind].get(a, 0), share(terms, idf, total))
    full = votes[1].copy()
    for a, v in votes[2].items():
        full[a] = max(full.get(a, 0), v)
    costs = {a: p * fees[a] for a, p in rank.items()}
    queues = {"size": sorted(rank, key=costs.get)}
    comparisons = {"parent": votes[0], "direct": votes[1], "extended": full}
    if expanded:
        comparisons["passage"] = votes[3]
    for arm, vote in comparisons.items():
        queues[arm] = (
            sorted(rank, key=lambda a, v=vote: costs[a] / (1 + 9 * v.get(a, 0)))
            if vote
            else queues["size"]
        )
        counts[arm + "_no_vote"] += int(not vote)
        counts[arm + "_eligible"] += len(vote)
    counts.update(requests=1, earlier_improved_rank_score=int(full != votes[1]))
    return queues


def validate(props, links, owner, docs):
    assert links == props["links"] and links.keys() == owner.keys()
    for a, items in links.items():
        for u, l, h, x, y, terms, remote in items:
            assert remote == (owner[a] != u)
            assert 0 <= l < h <= len(docs[u]["content"]) and 0 <= x < y <= len(
                docs[a]["content"]
            )
            left = words(docs[u]["content"][l:h])
            right = words(docs[a]["content"][x:y])
            assert terms == sorted(left & right) and right - left


def scan(s, native, prior, main, old, out, *, expanded=False):
    arms = EXTRA if expanded else ARMS
    root = out / "pages"
    root.mkdir()
    (out / "index").symlink_to(main / "index", target_is_directory=True)
    counts = Counter()
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        owner = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        props = json.loads((out / "proposals" / name).read_text())
        links = json.loads((out / "links" / name).read_text())
        validate(props, links, owner, docs)
        idx = postings(
            props["requests"],
            links,
            owner,
            {a: docs[a]["content"] for a in owner} if expanded else None,
        )
        questions = json.loads((native / "input" / name).read_text())["questions"]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        traces = json.loads((prior / "traces" / name).read_text())
        previous = json.loads((main / "pages" / name).read_text())
        reference = json.loads((old / "pages" / name).read_text())
        result = []
        for trace, series, seq, q, control in zip(
            traces, previous, ranks, questions, reference, strict=True
        ):
            base = prefix(trace[CAP]) + series["wide"]
            assert len(base) == END + 1
            assert all(
                sum(fees[k] for k in page) <= (int(CAP) if i == 0 else PAGE)
                for i, page in enumerate(base)
            )
            rank = {r.replies[i]: j for j, i in enumerate(seq, 1) if r.replies[i]}
            queues = orders(
                rank, fees, idx, words(q["text"]), counts, expanded=expanded
            )
            record = {a: {} for a in arms}
            for rate, _, _, picked in reallocate(
                base, fees, queues, sum(fees.values())
            ):
                for arm, chunk in picked.items():
                    record[arm][str(rate)] = chunk
                for arm in ("wide", "size"):
                    assert record[arm][str(rate)] == control[arm][str(rate)]
                for arm in arms[2:]:
                    counts[f"{arm}_changed_{rate}"] += int(
                        picked[arm] != picked["size"]
                    )
                counts[f"earlier_changed_{rate}"] += int(
                    picked["direct"] != picked["extended"]
                )
            result.append(record)
        (root / name).write_text(dump(result))
        print(scope, flush=True)
    assert counts["requests"] == 2000
    save(out / "activity.csv", [dict(counts)])
    reports = Counter()

    def fixture(raw, case, rank, fees, links):
        src = case["source"]
        text = raw[src]["text"]
        clauses = list(parts(text, True, polite=expanded))
        proposals = {}
        for k in rank:
            if case["stage"] == "arrival":
                assert int(raw[k]["received"]) <= int(raw[src]["received"])
            proposals[k] = list(
                align(
                    [(src, *clause) for clause in clauses],
                    list(parts(raw[k]["text"], False)),
                    False,
                )
            )
        reports["request_parts"] += len(clauses)
        reports["link_count"] += sum(map(len, proposals.values()))
        idx = postings(
            {src: clauses},
            proposals,
            dict.fromkeys(rank, src),
            {a: raw[a]["text"] for a in rank} if expanded else None,
        )
        return orders(rank, fees, idx, words(text), reports, expanded=expanded)

    incidents(native, out, ranker=fixture)
    save(out / "report_activity.csv", [dict(reports)])


if __name__ == "__main__":
    scan(*map(Path, sys.argv[1:]))
