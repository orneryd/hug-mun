"""The published arm has no page, byte, depth, top-k or per-record cutoff."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from closure import Scope, indexed, named_streams
from dialogue_pack import chats
from facets import Postings, features
from measure import save
from read_review import revision_links, snapshot
from second_read import load
from selection import verified

ARMS = (
    "tight",
    "joint",
    "offers",
    "open",
    "resume",
    "no_pair",
    "no_time",
    "no_guide",
    "no_revision",
    "lexical",
    "archive",
)


def run(s, x, prior, timelines, facets, joint, out):
    parsed = load(facets / "clues.json")
    questions = load(prior / "questions.json")
    dest = out / "rows"
    dest.mkdir()
    totals = defaultdict(Counter)
    for history, ts, _ in chats(s, False):
        name = history + ".json"
        file = history + ".npz"
        reader, docs, parents, _, groups, fees = snapshot(s, history, ts)
        pos = {k: i for i, k in enumerate(docs)}
        walks = load(x / "walks" / name)
        pairs = verified(x, name, walks)
        assert dict(pairs) == {v: k for k, v in parents.items()}
        revisions, _ = revision_links(reader.keys, reader.episode, docs)
        scope = Scope(docs, pairs, groups, revisions)
        streams = indexed(load(timelines / "streams" / name))
        qs = [text for text, _ in questions[history]]
        assert qs == [r["text"] for r in load(x / "queries" / name)["reads"]]
        queries = [features(text, parsed[text]) for text in qs]
        idx = Postings({k: v["content"] for k, v in docs.items()}, queries)
        with np.load(joint / "trial/depth" / file) as ref:
            assert ref["ids"].tolist() == list(docs)
            tight = ref["tight"] <= 5
            previous = ref["joint"] <= 5
            offers = ref["unionoffers"]
        data = {a: np.zeros_like(tight) for a in ARMS}
        for i, (q, (typed, words), walk) in enumerate(
            zip(qs, queries, walks["reads"], strict=True)
        ):

            def hits(tokens, idx=idx):
                return {k for w in tokens for k in idx.rows[w]}

            seed = hits(typed)
            guide = set(walk["guided"])
            assert guide <= set(walk["pool"]) <= scope.ids
            paths = named_streams(streams, q)
            new = seed | guide
            old = {k for k, j in pos.items() if tight[i, j]}
            prior_offer = {k for k, j in pos.items() if offers[i, j]}
            all_offers = old | prior_offer
            for k in prior_offer:
                p = parents.get(k, k)
                all_offers.add(p)
                all_offers.update(groups.get(p, ()))
            data["tight"][i] = tight[i]
            data["joint"][i] = previous[i]
            data["archive"][i] = True
            data["offers"][i, [pos[k] for k in all_offers]] = True
            for a, start, skip in (
                ("open", new, ()),
                ("resume", new | old, ()),
                ("no_pair", new, ("pair",)),
                ("no_time", new, ("timeline",)),
                ("no_guide", seed, ()),
                ("no_revision", new, ("revision",)),
                ("lexical", new | hits(words), ()),
            ):
                got, depth = scope.expand(start, paths, skip)
                assert start <= got <= scope.ids
                data[a][i, [pos[k] for k in got]] = True
                totals[a].update(
                    n=1,
                    empty=int(not got),
                    no_guided=int(not guide),
                    no_stream=int(not paths),
                    no_expansion=int(got == start),
                    seeds=len(start),
                    expanded=len(got - start),
                    whole=int(got == scope.ids),
                )
                totals[a]["max_hops"] = max(depth, totals[a]["max_hops"])
            for a in ("no_pair", "no_guide", "no_time", "no_revision"):
                assert np.all(~data[a][i] | data["open"][i])
                totals[a].update(
                    affected=int(np.any(data[a][i] != data["open"][i])),
                    unique=int((data["open"][i] & ~data[a][i]).sum()),
                )
            for a in ("open", "resume", "lexical"):
                totals[a].update(affected=0, unique=0)
            assert np.all(~data["open"][i] | data["resume"][i])
            assert np.all(~tight[i] | data["resume"][i])
        np.savez_compressed(
            dest / file,
            ids=np.array(list(docs)),
            fees=np.array(list(fees.values())),
            **data,
        )
    assert all(d["n"] == 2000 for d in totals.values())
    save(out / "paths.csv", [dict(arm=a, **d) for a, d in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
