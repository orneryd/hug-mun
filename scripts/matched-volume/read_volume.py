"""Uncapped replays over the frozen query and source projections."""

import sys
from pathlib import Path

import numpy as np
from closure import Scope, indexed, named_streams
from date_roles import query
from dialogue_pack import chats
from event_intervals import TOKEN
from matching import COMPARE, RADII, REPEATS, components, controls, windows
from read_review import revision_links, snapshot
from second_read import load
from selection import verified

ARMS = (
    "both",
    "dual",
    "broad",
    "direct",
    "span",
    "pad",
    "protected",
    "swapped",
    "byte_equal",
    "blind",
    "topic_only",
    "other_only",
    *(f"pad{n}" for n in RADII),
)


def run(s, x, prior, timelines, previous, out):
    questions = load(prior / "questions.json")
    dest = out / "rows"
    dest.mkdir()
    for history, ts, _ in chats(s, False):
        name = history + ".json"
        filename = history + ".npz"
        with np.load(previous / "trial/rows" / filename) as ref:
            kind = ref["kind"]
            data = {a: ref[a] for a in ("both", "dual", "broad")}
            ids = ref["ids"]
        for a in ARMS[3:]:
            data[a] = data["both"].copy()
        qs = [q for q, _ in questions[history]]
        repeats = {}
        todo = [(j, query(q)) for j, q in enumerate(qs) if kind[j] != "none"]
        if todo:
            reader, docs, parents, _, groups, fees = snapshot(s, history, ts)
            assert ids.tolist() == list(docs)
            pos = {k: i for i, k in enumerate(docs)}
            keys = list(docs)
            walks = load(x / "walks" / name)
            pairs = verified(x, name, walks)
            assert dict(pairs) == {v: k for k, v in parents.items()}
            revisions, _ = revision_links(reader.keys, reader.episode, docs)
            scope = Scope(docs, pairs, groups, revisions)
            table = indexed(load(timelines / "streams" / name))
            vocab = set().union(*(p.subject for _, p in todo))
            post = {t: set() for t in vocab}
            for k, d in docs.items():
                for t in set(TOKEN.findall(d["content"].casefold())) & vocab:
                    post[t].add(parents.get(k, k))
            for j, p in todo:
                assert kind[j] == p.axis

                def members(a, keys=keys, data=data, j=j):
                    return {keys[i] for i in np.flatnonzero(data[a][j])}

                base, dual, broad = map(members, ARMS[:3])
                paths = named_streams(table, qs[j])
                hits = set().union(*(post[t] for t in p.subject))
                episodes = reader.links["episodes"]
                sections = [
                    episodes[e] for e in sorted({reader.episode[k] for k in hits})
                ]
                full, span, pad = windows(sections, hits)

                def grow(start, base=base, scope=scope, paths=paths):
                    return base | scope.expand(start, paths)[0]

                assert grow(full) == broad
                choices = {"direct": grow(hits), "span": grow(span), "pad": grow(pad)}
                choices["protected"] = dual | choices["pad"]
                assert (
                    choices["direct"]
                    <= choices["span"]
                    <= choices["pad"]
                    <= choices["protected"]
                    <= broad
                )
                prev = choices["protected"]
                for n in RADII:
                    more = dual | grow(windows(sections, hits, n)[2])
                    assert prev <= more <= broad
                    choices[f"pad{n}"] = more
                    prev = more
                bundles = list(components(scope, paths, base))
                key = f"20261221/{history}/{j}"
                choices.update(controls(scope, paths, base, broad, fees, key, bundles))
                extra = np.zeros((REPEATS, len(COMPARE), len(keys)), dtype=bool)
                for rep in range(REPEATS):
                    arms = (
                        choices
                        if rep == 0
                        else controls(
                            scope, paths, base, broad, fees, key + f"/{rep}", bundles
                        )
                    )
                    for idx, a in enumerate(COMPARE):
                        extra[rep, idx, [pos[k] for k in arms[a]]] = True
                repeats[f"draws{j}"] = np.packbits(extra, axis=2)
                for a, got in choices.items():
                    assert base <= got <= scope.ids
                    data[a][j, [pos[k] for k in got]] = True
        np.savez_compressed(dest / filename, ids=ids, kind=kind, **data, **repeats)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
