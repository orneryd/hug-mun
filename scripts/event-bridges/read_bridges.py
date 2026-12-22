"""Uncapped continuation with separate event and open-topic retrieval."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from closure import Scope, indexed, named_streams
from dialogue_pack import chats
from event_intervals import TOKEN, anchors, connect, decompose
from measure import save
from read_review import revision_links, snapshot
from second_read import load
from selection import verified

ARMS = (
    "resume",
    "anchors",
    "episode",
    "stream",
    "both",
    "no_bonus",
    "sessions",
    "shifted",
)


def plans(ends, episodes, streams):
    left, right = ends
    seeds = left | right
    episode, n = connect(episodes, left, right)
    stream, m = connect(streams, left, right)
    return (
        {
            "anchors": seeds,
            "episode": seeds | episode,
            "stream": seeds | stream,
            "both": seeds | episode | stream,
        },
        n,
        m,
    )


def run(s, x, prior, timelines, previous, out):
    questions = load(prior / "questions.json")
    dest = out / "rows"
    dest.mkdir()
    totals = defaultdict(Counter)
    for history, ts, _ in chats(s, False):
        name = history + ".json"
        filename = history + ".npz"
        reader, docs, parents, _, groups, fees = snapshot(s, history, ts)
        pos = {k: j for j, k in enumerate(docs)}
        walks = load(x / "walks" / name)
        pairs = verified(x, name, walks)
        assert dict(pairs) == {v: k for k, v in parents.items()}
        revisions, _ = revision_links(reader.keys, reader.episode, docs)
        scope = Scope(docs, pairs, groups, revisions)
        timelines_here = load(timelines / "streams" / name)
        table = indexed(timelines_here)
        streams = [r["ids"] for r in timelines_here]
        episodes = reader.links["episodes"]
        roots = set(reader.keys)
        assert all(
            set(e) <= roots and len(e) == len(set(e)) for e in streams + episodes
        )
        rotation = dict(
            zip(
                reader.keys,
                reader.keys[len(roots) // 2 :] + reader.keys[: len(roots) // 2],
                strict=True,
            )
        )
        qs = [text for text, _ in questions[history]]
        assert qs == [r["text"] for r in load(x / "queries" / name)["reads"]]
        parts = [decompose(q) for q in qs]
        vocab = set().union(*(a | b for _, a, b in parts))
        post = {k: set() for k in vocab}
        for k, d in docs.items():
            for term in set(TOKEN.findall(d["content"].casefold())) & vocab:
                post[term].add(parents.get(k, k))
        with np.load(previous / "trial/rows" / filename) as ref:
            assert ref["ids"].tolist() == list(docs) and ref["fees"].tolist() == list(
                fees.values()
            )
            frozen = ref["resume"]
            data = {a: frozen.copy() for a in ARMS}
        for i, (q, (kind, a, b), walk) in enumerate(
            zip(qs, parts, walks["reads"], strict=True)
        ):
            stats = totals[kind]
            stats.update(n=1)
            if kind in ("other", "unbound"):
                continue
            guided = {parents.get(k, k) for k in walk["guided"]}
            assert guided <= roots
            left, right = anchors(post, a, guided), anchors(post, b, guided)
            choices, n, m = plans((left, right), episodes, streams)
            lo, hi = anchors(post, a, set()), anchors(post, b, set())
            choices["no_bonus"] = (
                plans((lo, hi), episodes, streams)[0]["both"]
                if (lo, hi) != (left, right)
                else choices["both"]
            )
            choices["sessions"] = {
                k
                for j in {reader.episode[k] for k in left | right}
                for k in episodes[j]
            }
            choices["shifted"] = (left | right) | {
                rotation[k] for k in choices["both"] - (left | right)
            }
            stats.update(
                no_left=int(not left),
                no_right=int(not right),
                guided_added=len((left | right) - (lo | hi)),
                episode=int(bool(n)),
                streams=int(bool(m)),
                no_path=int(not n and not m),
                episode_paths=n,
                stream_paths=m,
            )
            old = data["resume"][i]
            paths = named_streams(table, q)
            for arm, keys in choices.items():
                seeds = {k for k in keys if not old[pos[k]]}
                if seeds:
                    found, _ = scope.expand(seeds, paths)
                    data[arm][i, [pos[k] for k in found]] = True
            for sub in ("resume", "anchors", "episode", "stream", "no_bonus"):
                assert np.all(~data[sub][i] | data["both"][i])
            stats.update(
                changed=int(not np.array_equal(old, data["both"][i])),
                bridge_changed=int(
                    not np.array_equal(data["anchors"][i], data["both"][i])
                ),
            )
        np.savez_compressed(
            dest / filename,
            ids=np.array(list(docs)),
            kind=np.array([k for k, _, _ in parts]),
            **data,
        )
    assert sum(v["n"] for v in totals.values()) == 2000
    fields = sorted(set().union(*totals.values()))
    save(
        out / "paths.csv",
        [
            dict(kind=k, **{field: v[field] for field in fields})
            for k, v in sorted(totals.items())
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
