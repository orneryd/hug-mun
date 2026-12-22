"""Append provisional evidence to the frozen, uncapped bridge reader."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from closure import Scope, indexed, named_streams
from date_roles import DATE, dates, query, status
from dialogue_pack import chats
from event_intervals import TOKEN, anchors
from measure import save
from read_review import revision_links, snapshot
from second_read import load
from selection import verified

ARMS = (
    "both",
    "sessions",
    "subject",
    "dual",
    "supported",
    "reverse",
    "broad",
    "sessions_dual",
)


def run(s, x, prior, timelines, previous, out):
    questions = load(prior / "questions.json")
    dest = out / "rows"
    dest.mkdir()
    stats = defaultdict(Counter)
    sources = []
    for history, ts, _ in chats(s, False):
        name = history + ".json"
        filename = history + ".npz"
        reader, docs, parents, _, groups, _fees = snapshot(s, history, ts)
        pos = {k: j for j, k in enumerate(docs)}
        walks = load(x / "walks" / name)
        pairs = verified(x, name, walks)
        assert dict(pairs) == {v: k for k, v in parents.items()}
        revisions, _ = revision_links(reader.keys, reader.episode, docs)
        scope = Scope(docs, pairs, groups, revisions)
        table = indexed(load(timelines / "streams" / name))
        episodes = reader.links["episodes"]
        qs = [t for t, _ in questions[history]]
        assert qs == [r["text"] for r in load(x / "queries" / name)["reads"]]
        plans = [query(t) for t in qs]
        vocab = set().union(*(p.subject for p in plans if p))
        post = {k: set() for k in vocab}
        evidence = {}
        if vocab:
            for k, d in docs.items():
                text = d["content"]
                for term in set(TOKEN.findall(text.casefold())) & vocab:
                    post[term].add(parents.get(k, k))
                if k not in parents and DATE.search(text):
                    found = list(dates(text))
                    if found:
                        evidence[k] = found
                        sources.extend(
                            [history, k, role, day.isoformat(), a, b]
                            for role, day, a, b, _ in found
                        )
        with np.load(previous / "trial/rows" / filename) as ref:
            assert ref["ids"].tolist() == list(docs)
            both = ref["both"]
            data = {a: both.copy() for a in ARMS}
            data["sessions"] = ref["sessions"]
            data["sessions_dual"] = data["sessions"].copy()
        for i, (q, p, walk) in enumerate(zip(qs, plans, walks["reads"], strict=True)):
            if p is None:
                continue
            guided = {parents.get(k, k) for k in walk["guided"]}
            seed = anchors(post, p.subject, guided)
            labels = {k: status(p, evidence.get(k, ())) for k in seed}
            dual = {k for k in seed if labels[k] != "outside"}
            choices = {
                "subject": seed,
                "dual": dual,
                "supported": {k for k in seed if labels[k] == "inside"},
                "reverse": {
                    k for k in seed if status(p, evidence.get(k, ()), True) != "outside"
                },
                "broad": set().union(*(post[t] for t in p.subject)),
                "sessions_dual": dual,
            }
            stats[p.axis].update(
                n=1,
                terms=len(p.subject),
                anchors=len(seed),
                empty=int(not seed),
                guided=len(seed & guided),
                bonus=len(seed - anchors(post, p.subject, set())),
                questions_inside=int("inside" in labels.values()),
                questions_outside=int("outside" in labels.values()),
            )
            stats[p.axis].update(labels.values())
            paths = named_streams(table, q)
            cache = {}
            for arm, keys in choices.items():
                sections = frozenset(reader.episode[k] for k in keys)
                if sections not in cache:
                    starts = {k for j in sections for k in episodes[j]}
                    got, _ = scope.expand(starts, paths)
                    cache[sections] = [pos[k] for k in got]
                data[arm][i, cache[sections]] = True
            for small, big in (
                ("both", "dual"),
                ("supported", "dual"),
                ("dual", "subject"),
                ("subject", "broad"),
                ("sessions", "sessions_dual"),
            ):
                assert np.all(~data[small][i] | data[big][i])
        np.savez_compressed(
            dest / filename,
            ids=np.array(list(docs)),
            kind=np.array([p.axis if p else "none" for p in plans]),
            **data,
        )
    (out / "spans.json").write_text(json.dumps(sources))
    fields = sorted({"inside", "outside", "multiple", "unknown"}.union(*stats.values()))
    save(
        out / "roles.csv",
        [dict(axis=k, **{f: v[f] for f in fields}) for k, v in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
