"""Select whole groups. No benchmark labels or rubric files in this stage."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from activities import bridge, index_tasks, neighbors
from build_activity import write
from closure import Scope, indexed, named_streams
from dialogue_pack import chats
from matching import components
from read_events import load
from read_review import revision_links, snapshot
from selection import verified
from timeline_axes import keywords


class Activity:
    def __init__(self, native, file, keys):
        data = load(native / "features" / file)
        assert set(keys) == data["terms"].keys() == data["tags"].keys()
        self.tags = data["tags"]
        self.terms = {k: set(v) for k, v in data["terms"].items()}
        self.groups = [
            r["ids"] for r in load(native / "streams" / file) if r["role"] == "activity"
        ]
        if len(keys) == 1 and not self.groups:
            self.groups = [list(keys)]
        assert Counter(k for g in self.groups for k in g) == Counter(list(keys))
        self.loc = {k: i for i, g in enumerate(self.groups) for k in g}
        self.pos = {k: i for i, k in enumerate(keys)}
        self.freq = Counter(t for v in self.terms.values() for t in v)
        self.post = index_tasks(self.groups, self.terms)
        self.features = [
            {
                t
                for k in g
                for t in self.terms[k]
                if 1 < len(self.post[t]) <= max(4, len(keys) // 100)
            }
            for g in self.groups
        ]

    def search(self, query):
        # Match a pair of descriptive terms or one particularly rare term.
        return {
            k
            for t in query
            for i in self.post.get(t, ())
            for k in self.groups[i]
            if t in self.terms[k]
            and (
                len(self.terms[k] & query) >= 2
                or self.freq[t] <= max(2, len(self.pos) // 200)
            )
        }

    def routes(self, seeds):
        here = {self.loc[k] for k in seeds}
        there = bridge(here, self.post, self.features)

        def expand(ids):
            return {k for i in ids for k in self.groups[i]}

        return expand(here), expand(there)


def extend(index, scope, paths, base, seeds):
    here, there = index.routes(seeds)

    def grow(ids):
        return base | scope.expand(ids, paths)[0]

    direct = grow(seeds)
    local = grow(here)
    activity = grow(there)
    add = activity - direct
    assert base <= direct <= local <= activity <= scope.ids
    near = set()
    if add:
        pool = list(components(scope, paths, direct))
        near = neighbors(pool, add, seeds, index.pos)
    assert len(near) == len(add) and not direct & near
    return {
        "broad": base,
        "direct": direct,
        "local": local,
        "activity": activity,
        "near": direct | near,
        "all": scope.ids,
    }


def run(s, x, t, b, e, native, out):
    dest = out / "reads"
    dest.mkdir()
    for name, ts, _ in chats(s, False):
        file = name + ".json"
        reader, docs, parents, _, groups, fees = snapshot(s, name, ts)
        walks = load(x / "walks" / file)
        pairs = verified(x, file, walks)
        assert dict(pairs) == {v: k for k, v in parents.items()}
        links, _ = revision_links(reader.keys, reader.episode, docs)
        scope = Scope(docs, pairs, groups, links)
        table = indexed(load(t / "streams" / file))
        index = Activity(native, file, docs)
        with np.load(b / "trial/order" / (name + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            previous = z["dynamic"]
        exits = load(e / "trial/events" / file)
        qs = load(x / "queries" / file)["reads"]
        rows = []
        for q, walk, times, gate in zip(
            qs, walks["reads"], previous, exits, strict=True
        ):
            query = keywords(q["text"])
            paths = named_streams(table, q["text"])
            base = {k for k, z in zip(docs, times, strict=True) if z}
            guided = set(walk["guided"])
            seeds = index.search(query) | guided | set(q["base"])
            arms = extend(index, scope, paths, base, seeds)
            when = gate["stop"]["cursor"]
            early = {}
            if when:
                seen = {k for k, z in zip(docs, times, strict=True) if 0 < z <= when}
                early = {
                    k: sorted(v - seen)
                    for k, v in extend(index, scope, paths, seen, seeds).items()
                    if k != "all"
                }
            rows.append(
                {
                    "added": {
                        a: sorted(v - base) for a, v in arms.items() if a != "all"
                    },
                    "early": early,
                    "when": when,
                    "guided": len(guided),
                    "paths": len(paths),
                    "seeds": len(seeds),
                    "cost": {
                        a: [len(v), sum(fees[k] for k in v)] for a, v in arms.items()
                    },
                }
            )
        write(dest / file, rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
