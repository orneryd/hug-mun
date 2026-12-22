"""Post-seal diagnostic. No labels or computed decisions are returned to the reader."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from facets import TOKEN, features, graph
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot
from reserve_roles import buy
from second_read import load
from selection import verified


def run(s, x, timelines, prior, prev, out):
    qtext = load(prior / "questions.json")
    parsed = load(prev / "clues.json")
    rows = iter(load(out / "trace.json"))
    miss = Counter()
    movement = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        name = scope + ".json"
        pairs = verified(x, name, load(x / "walks" / name))
        edges = graph(set(docs), pairs, load(timelines / "streams" / name))
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = dict(f)
        for i, q in enumerate(
            q for section in ast.literal_eval(meta).values() for q in section
        ):
            r = next(rows)
            assert (r["scope"], r["i"]) == (scope, i)
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            required = {ix[j][0] for j in flatten(raw)}
            depth = d["tight"][i]
            gap = {k for k in required if depth[pos[k]] > 5}
            if gap:
                offered = {k for k in gap if d["unionoffers"][i, pos[k]]}
                cheap = {
                    k
                    for k in offered
                    if sum(
                        fees[j]
                        for j in ({k} | set(groups.get(parents.get(k, k), ())))
                        if depth[pos[j]] > 4
                    )
                    <= 2000
                }
                visible = {k for k, j in pos.items() if depth[j] <= 4}
                planned = {k for k, j in pos.items() if depth[j] == 5}
                paid = int(d["tightcost"][i, 4])
                assert paid <= LIMIT
                fits = {
                    k
                    for k in cheap
                    if buy(
                        [k],
                        visible,
                        planned,
                        planned,
                        [],
                        fees,
                        groups,
                        parents,
                        paid,
                        True,
                    )[0]
                }
                miss.update(
                    incomplete=1,
                    missing=len(gap),
                    offered=len(offered),
                    under_cap=len(cheap),
                    fits=len(fits),
                    single=int(len(gap) == 1),
                    single_offered=int(len(gap) == 1 and bool(offered)),
                    single_under_cap=int(len(gap) == 1 and bool(cheap)),
                    single_fits=int(len(gap) == 1 and bool(fits)),
                )
            text = qtext[scope][i][0]
            typed, words = features(text, parsed[text])

            def match(k, words=words, typed=typed, docs=docs):
                return bool(
                    (words | typed.keys()).intersection(
                        TOKEN.findall(docs[k]["content"].casefold())
                    )
                )

            for a in ("weighted", "guarded", "strict"):
                lost = {k for k in required - gap if d[a][i, pos[k]] > 5}
                added = {k for k in gap if d[a][i, pos[k]] <= 5}
                for way, keys in (("added", added), ("lost", lost)):
                    c = movement[a, way]
                    c.update(
                        count=len(keys),
                        user=sum(k not in parents for k in keys),
                        direct=sum(match(k) for k in keys),
                        changes_complete=int(
                            bool(keys)
                            and (
                                (not gap)
                                if way == "lost"
                                else added == gap and not lost
                            )
                        ),
                    )
                    for kind in ("pair", "timeline"):
                        c[kind] += sum(
                            any(
                                path == kind and depth[pos[other]] <= 5 and match(other)
                                for path, other in edges.get(k, ())
                            )
                            for k in keys
                        )
    assert next(rows, None) is None and miss["single"] == 66
    save(out / "headroom.csv", [dict(miss)])
    save(
        out / "movements.csv",
        [dict(arm=a, direction=d, **v) for (a, d), v in movement.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
