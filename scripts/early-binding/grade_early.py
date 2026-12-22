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
from reserve_roles import ARMS, BASE, load


def run(s, src, out):
    score_exchange.run(
        s,
        src / "trial",
        out,
        arms=("tight", "targeted", *ARMS),
        controls=tuple(k for k in BASE if k not in ("tight", "targeted")),
        primary="early",
        compare=("tight", "targeted", *ARMS[1:]),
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
            hits = set(row["hits"])
            audit.update(
                scored=1,
                active=int(bool(hits)),
                missing=int(bool(gap)),
                active_gap=int(bool(hits and gap)),
                needed=len(gap),
                offered=len(hits),
                single=int(len(gap) == 1),
                single_active=int(len(gap) == 1 and bool(hits)),
                useful_user=sum(docs[k]["role"] == "user" for k in hits & gap),
                useful=len(hits & gap),
                possible=int(bool(gap) and gap <= hits and len(gap) == 1),
            )
            for a in ARMS:
                now = d[a][i, ids] <= 5
                if a == "late_both":
                    assert np.all(now | ~old)
                stats[a].update(
                    scored=1,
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
