"""Measure target accuracy only after sealing, including the prior 43 affordable gaps."""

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
from preference import LIMIT
from read_review import snapshot
from select_event import ARMS, BASE, PRIOR


def run(s, previous, out):
    score_exchange.run(
        s,
        previous,
        out,
        arms=PRIOR + ARMS,
        controls=tuple(k for k in BASE if k not in PRIOR),
        primary="focused",
        compare=tuple(k for k in PRIOR + ARMS if k != "focused"),
    )
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = dict(f)
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            feasible = False
            if gap and all(d["eligiblemask"][i, pos[k]] for k in gap):
                room = (
                    LIMIT
                    - int(d["conditionalcost"][i, -1])
                    + sum(
                        fees[k]
                        for k in parents
                        if ctl[pos[k]] == 5
                        and k not in want
                        and parents[k] not in groups
                    )
                )
                feasible = sum(fees[k] for k in gap) <= min(room, 8000)
            potential, target, fresh = map(int, d["nominations"][i])
            need = {pos[k] for k in gap}
            for arm in ARMS:
                held = d[arm + "held"][i]
                hit = target in need and held[target]
                got = d[arm][i]
                lost = sum(ctl[pos[k]] <= 5 and got[pos[k]] > 5 for k in want)
                totals[arm].update(
                    scored=1,
                    missing=len(gap),
                    proposed=int(target >= 0),
                    cited_proposals=int(target in need),
                    received=int(held.any()),
                    useful=int(hit),
                    useful_zero=int(hit and not fresh),
                    useful_fresh=int(hit and fresh),
                    lost=lost,
                    feasible=int(feasible),
                    required=len(gap) if feasible else 0,
                    eligible_target=int(feasible and potential in need),
                    accepted_target=int(feasible and hit),
                    zero_target=int(feasible and hit and not fresh),
                    completed=int(feasible and all(got[pos[k]] <= 5 for k in want)),
                    changed_vs_focused=int(not np.array_equal(got, d["focused"][i])),
                )
    assert all(
        (r["scored"], r["feasible"], r["required"]) == (1733, 43, 59)
        for r in totals.values()
    )
    save(out / "gaps.csv", [dict(arm=k, **v) for k, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
