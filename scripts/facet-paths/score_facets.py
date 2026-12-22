"""Join target addresses after both selection and source trace are sealed."""

import ast
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import score_exchange
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from select_facets import ARMS, BASE, load


def run(s, src, out):
    score_exchange.run(
        s,
        src / "trial",
        out,
        arms=("tight", "early", *ARMS),
        controls=tuple(k for k in BASE if k not in ("tight", "early")),
        primary="intersect",
        compare=("tight", "early", *ARMS[1:]),
    )
    stats = {k: Counter() for k in ARMS}
    audit = Counter()
    rows = iter(load(out / "trace.json"))
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as data:
            d = dict(data)
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            row = next(rows)
            assert (row["scope"], row["i"]) == (scope, i)
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            ids = [pos[k] for k in want]
            old = d["tight"][i, ids] <= 5
            gap = {k for k in want if d["tight"][i, pos[k]] > 5}
            hits = {k for k in gap if d["intersectoffers"][i, pos[k]]}
            audit.update(
                scored=1,
                active=int(d["intersectoffers"][i].any()),
                missing=int(bool(gap)),
                active_gap=int(bool(gap) and d["intersectoffers"][i].any()),
                needed=len(gap),
                offered=int(d["intersectoffers"][i].sum()),
                single=int(len(gap) == 1),
                single_active=int(len(gap) == 1 and d["intersectoffers"][i].any()),
                useful_user=sum(docs[k]["role"] == "user" for k in hits & gap),
                useful=len(hits & gap),
                possible=int(bool(gap) and gap <= hits and len(gap) == 1),
            )
            for a in ARMS:
                now = d[a][i, ids] <= 5
                offers = d[a + "offers"][i]
                assert not np.any(offers & (d["tight"][i] <= 5))
                assert np.all(~d[a + "held"][i] | offers)
                assert np.array_equal(d[a][i] <= 4, d["tight"][i] <= 4)
                opportunities = sum(bool(offers[pos[k]]) for k in gap)
                stats[a].update(
                    scored=1,
                    offers=int(offers.sum()),
                    useful=opportunities,
                    single_offered=int(len(gap) == 1 and opportunities == 1),
                    added=int((now & ~old).sum()),
                    purchased_hit=int(d[a + "held"][i, ids].sum()),
                    user_added=sum(
                        docs[k]["role"] == "user" and d[a][i, pos[k]] <= 5 for k in gap
                    ),
                    user_lost=sum(
                        docs[k]["role"] == "user" and d[a][i, pos[k]] > 5
                        for k in want - gap
                    ),
                    lost=int((old & ~now).sum()),
                    won=int(now.all() and not old.all()),
                    lost_sets=int(old.all() and not now.all()),
                    changed=int(not np.array_equal(d[a][i], d["tight"][i])),
                )
    assert next(rows, None) is None and audit["scored"] == 1733
    save(out / "ceiling.csv", [dict(audit)])
    save(out / "vs_compact.csv", [dict(arm=a, **v) for a, v in stats.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
