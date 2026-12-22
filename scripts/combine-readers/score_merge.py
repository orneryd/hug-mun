"""Only the grader sees reference bindings. Score the union and both distinct wins."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import score_exchange
from combine_pages import ARMS, BASE, PRIOR
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def run(s, prior, out):
    trials = PRIOR + ARMS
    score_exchange.run(
        s,
        prior,
        out,
        arms=trials,
        controls=tuple(a for a in BASE if a not in PRIOR),
        primary="combined",
        compare=tuple(a for a in trials if a != "combined"),
    )
    tally = defaultdict(Counter)
    union = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = dict(f)
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            assert want
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            room = (
                LIMIT
                - int(d["conditionalcost"][i, -1])
                + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5 and k not in want and parents[k] not in groups
                )
            )
            feasible = (
                bool(gap)
                and all(d["eligiblemask"][i, pos[k]] for k in gap)
                and sum(fees[k] for k in gap) <= min(room, 8000)
            )
            need = [pos[k] for k in want]
            missed = [pos[k] for k in gap]
            good = {a: bool((d[a][i, need] <= 5).all()) for a in trials}
            t = bool(gap and good["tight"])
            n = bool(gap and good["neutral_pair"])
            chosen = d["tightheld"][i] | d["neutral_pairheld"][i]
            union.update(
                n=1,
                affordable=int(feasible),
                missing=len(missed) if feasible else 0,
                proposed=int(chosen[missed].sum()) if feasible else 0,
                all_proposed=int(feasible and chosen[missed].all()),
                first=int(t),
                second=int(n),
                shared=int(t and n),
            )
            for a in trials:
                got = d[a][i] <= 5
                plus = d[a + "held"][i] & ~d["tightheld"][i]
                lost = (d["tight"][i] <= 5) & ~got
                tally[a].update(
                    n=1,
                    tight_gain_kept=int(t and good[a]),
                    pair_gain_kept=int(n and good[a]),
                    other_new=int(bool(gap) and good[a] and not (t or n)),
                    added_vs_tight=int(plus.sum()),
                    cited_added_vs_tight=int(plus[need].sum()),
                    cited_lost_vs_tight=int(lost[need].sum()),
                    won_vs_tight=int(good[a] and not good["tight"]),
                    lost_vs_tight=int(good["tight"] and not good[a]),
                    affordable=int(feasible),
                    received=int(got[missed].sum()) if feasible else 0,
                    completed=int(feasible and good[a]),
                    different=int(not np.array_equal(got, d["combined"][i] <= 5)),
                )
    assert (union["n"], union["affordable"], union["missing"]) == (1733, 43, 59)
    save(out / "union.csv", [dict(union)])
    save(out / "retention.csv", [dict(arm=k, **v) for k, v in tally.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
