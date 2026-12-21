"""Reorder the tail of a frozen reader. Never identify two reports by a word."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from bound_search import display, rank
from field_view import FieldReader
from measure import save
from search_chain import permute

from prepare_parents import names

ARMS = ("walk", "parent", "discussion", "local", "combined")


def rr(order):
    result = np.empty(len(order))
    result[order] = 1 / (61 + np.arange(len(order)))
    return result


def rank_topics(reader, groups, pos, i, q, request):
    walk = reader.orders["walk"][i]
    n = len(walk)
    episode = np.array([reader.episode[x] for x in reader.keys])
    length = np.bincount(episode)
    priority = rr(walk)
    discussion = np.bincount(episode, weights=priority) / length
    local = np.zeros(n)
    context = np.zeros(len(length))
    support = defaultdict(list)
    words = names(q)
    for frame in request["actions"]:
        for role in frame.values():
            for _, _, lemma in role:
                words.update(names(lemma))
    for word in sorted(words):
        for kind, weight in [("verb", 0.5), ("head", 1.0)]:
            key = kind + "/" + word
            links = groups.get(key)
            if not links:
                continue
            value = weight * np.log((n + 1) / (1 + len(links)))
            ids = [pos[src] for src, _, _ in links]
            local[ids] += value
            context[np.unique(episode[ids])] += value
            for src, a, b in links:
                support[reader.episode[src]].append([key, src, a, b])

    def ordered(score):
        return walk[np.argsort(-score[walk], kind="stable")]

    def fuse(second):
        return ordered(priority + 0.5 * rr(second))

    parent = ordered(local + context[episode] / np.sqrt(length[episode]))
    orders = {
        "walk": walk,
        "discussion": fuse(ordered(discussion[episode])),
        "local": fuse(ordered(local)),
        "parent": parent,
        "combined": fuse(parent),
    }
    return {k: permute(walk[:24], v) for k, v in orders.items()}, support


def page(reader, arm, i, support, offset=24, count=72):
    result = reader.fetch(i, offset=offset, count=count, arm=arm)
    visible = {reader.keys[j] for j in reader.orders[arm][i, : offset + count]}
    for row in result["rows"]:
        row["topic_candidates"] = [
            {"topic": key, "source": src, "span": [a, b], "direct": row["user"] == src}
            for key, src, a, b in support.get(row["episode"], [])
            if src in visible
        ]
    return result


def run(s, out):
    dest = out / "orders"
    dest.mkdir()
    totals = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            reader = FieldReader(s / "chain-reader-v1/final/chains", graph)
            k = reader.scope
            file = k + ".json"
            groups = json.loads((out / "projected" / file).read_text())
            raw = json.loads((out / "input" / file).read_text())
            old = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            texts = {r["id"]: r["text"] for r in raw["reports"]}
            pos = {src: i for i, src in enumerate(reader.keys)}
            assert list(pos) == list(texts)
            totals.update(groups=len(groups), links=sum(map(len, groups.values())))
            paths = []
            for arm in ARMS[1:]:
                reader.orders[arm] = np.empty_like(reader.orders["walk"])
            for i, (q, answer) in enumerate(
                zip(raw["questions"], old["answers"], strict=True)
            ):
                orders, support = rank_topics(
                    reader, groups, pos, i, q["text"], answer["request"]
                )
                record = {"support": support, "fields": {}}
                totals.update(queries=1, no_topic=int(not support))
                for arm, order in orders.items():
                    assert np.array_equal(np.sort(order), np.arange(len(pos)))
                    assert np.array_equal(order[:24], orders["walk"][:24])
                    reader.orders[arm][i] = order
                    view = reader.fetch(i, count=96, arm=arm)
                    result = rank(
                        answer["request"], view, graph["values"], old["frames"]
                    )
                    record["fields"][arm] = result["ranking"]["bound"]
                    if arm == "walk":
                        assert record["fields"][arm] == answer["ranking"]["bound"]
                    if arm == "combined":
                        tail = page(reader, arm, i, support)
                        assert tail["decision"] is None
                        for r in tail["rows"]:
                            links = r["topic_candidates"]
                            assert r["status"] == "unverified"
                            totals.update(
                                tail=1,
                                direct=int(any(x["direct"] for x in links)),
                                near_only=int(
                                    bool(links) and not any(x["direct"] for x in links)
                                ),
                            )
                        values = display(result, graph["values"], old["frames"], texts)
                        assert values["decision"] is None
                paths.append(record)
            (dest / file).write_text(json.dumps(paths, separators=(",", ":")))
            np.savez(dest / (k + ".npz"), **{arm: reader.orders[arm] for arm in ARMS})
            print(k, flush=True)
    assert totals["queries"] == 2000
    save(out / "flow.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
