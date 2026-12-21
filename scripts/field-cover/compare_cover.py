"""Run the frozen grader and pair deliveries on scorable sets after sealing."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import score_exchange
from collection import ARMS, CONTROLS, TRIALS
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def run(s, u, out):
    score_exchange.run(
        s,
        u,
        out,
        arms=ARMS,
        controls=CONTROLS,
        primary="cover",
        compare=tuple(a for a in ARMS if a != "cover"),
    )
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as z:
            d = dict(z)
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            assert want
            need = [pos[k] for k in want]
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            feasible = False
            if gap and all(d["eligiblemask"][i, pos[k]] for k in gap):
                space = (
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
                feasible = sum(fees[k] for k in gap) <= min(space, 8000)
            prior = d["peak"][i, need] <= 5
            for a in ("peak", "tight") + TRIALS:
                seen = d[a][i, need] <= 5
                c = totals[a]
                c.update(
                    n=1,
                    won_vs_peak=int(seen.all() and not prior.all()),
                    lost_vs_peak=int(prior.all() and not seen.all()),
                    added_vs_peak=int((seen & ~prior).sum()),
                    missing_vs_peak=int((prior & ~seen).sum()),
                )
                if feasible:
                    c.update(
                        feasible=1,
                        required=len(gap),
                        taken=sum(bool(d[a + "held"][i, pos[k]]) for k in gap),
                        completed=int(seen.all()),
                    )
    assert all(
        (r["n"], r["feasible"], r["required"]) == (1733, 43, 59)
        for r in totals.values()
    )
    save(out / "gaps.csv", [dict(arm=a, **v) for a, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
