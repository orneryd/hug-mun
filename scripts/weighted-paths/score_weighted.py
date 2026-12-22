"""Join references only to sealed deliveries. Audit guards against the same proposal."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import score_exchange
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from select_weighted import ARMS, load


def run(s, src, out):
    historical = ("tight", "intersect", "union")
    score_exchange.run(
        s,
        src / "trial",
        out,
        arms=(*historical, *ARMS),
        controls=("reports", "ordinary", "conditional"),
        primary="guarded",
        compare=(*historical, *ARMS[1:]),
    )
    stats = defaultdict(Counter)
    vetoed = defaultdict(Counter)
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
            for a in ARMS:
                assert np.array_equal(d[a][i] <= 4, d["tight"][i] <= 4)
                assert np.all(~d[a + "held"][i] | d["unionoffers"][i])
                assert np.all(~d["tightheld"][i] | (d[a][i] <= 5))
            assert np.all((d["tight"][i] > 5) | (d["strict"][i] <= 5))
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            ids = [pos[k] for k in {ix[j][0] for j in flatten(raw)}]
            old = d["tight"][i, ids] <= 5
            for a in (*historical, *ARMS):
                now = d[a][i, ids] <= 5
                stats[a].update(
                    scored=1,
                    added=int((now & ~old).sum()),
                    lost=int((old & ~now).sum()),
                    selected_hit=int(d[a + "held"][i, ids].sum())
                    if a != "tight"
                    else 0,
                    won=int(now.all() and not old.all()),
                    lost_sets=int(old.all() and not now.all()),
                    changed=int(not np.array_equal(d[a][i], d["tight"][i])),
                )
            for a, control in (
                ("guarded", "weighted"),
                ("union_guard", "union"),
                ("strict", "weighted"),
            ):
                reason = row["choices"][a][1]
                ref = "tight" if reason else control
                assert np.array_equal(d[a][i], d[ref][i]) and np.array_equal(
                    d[a + "cost"][i], d[ref + "cost"][i]
                )
                alt = d[control][i, ids] <= 5
                if reason:
                    vetoed[a, reason].update(
                        n=1,
                        protected=int((old & ~alt).sum()),
                        foregone=int((alt & ~old).sum()),
                        saved_sets=int(old.all() and not alt.all()),
                        foregone_sets=int(alt.all() and not old.all()),
                    )
    assert next(rows, None) is None and all(v["scored"] == 1733 for v in stats.values())
    save(out / "vs_compact.csv", [dict(arm=a, **v) for a, v in stats.items()])
    save(
        out / "veto.csv",
        [dict(arm=a, reason=r, **v) for (a, r), v in sorted(vetoed.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
