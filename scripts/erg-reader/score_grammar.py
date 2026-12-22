"""Read references only after sealing and find the ceiling of the shortlists."""

import ast
import sys
from collections import Counter
from pathlib import Path

import grade_pairs
import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from grammar_vote import ARMS
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def run(
    s, prior, out, *, arms=ARMS, primary="grammar", own_list=False, inspect_gap=None
):
    grade_pairs.run(s, prior, out, arms=arms, primary=primary)
    stats = {a: Counter() for a in arms}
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
            need = {ix[j][0] for j in flatten(raw)}
            idx = [pos[k] for k in need]
            ctl = d["conditional"][i]
            gap = [k for k in need if ctl[pos[k]] > 5]
            room = (
                LIMIT
                - int(d["conditionalcost"][i, 4])
                + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5 and k not in need and parents[k] not in groups
                )
            )
            afford = (
                bool(gap)
                and all(d["eligiblemask"][i, pos[k]] for k in gap)
                and sum(fees[k] for k in gap) <= min(room, 8000)
            )
            if afford and inspect_gap is not None:
                inspect_gap(scope, i, gap, d, pos)
            for arm in arms:
                got = d[arm][i, idx] <= 5
                ref = d["neutral_pair"][i, idx] <= 5
                rank = d[arm + "rank"][i]
                short = rank if own_list else d["neutral_pairrank"][i]
                options = [pos[k] for k in gap if 0 < short[pos[k]] <= 4]
                changed = not np.array_equal(d[arm][i], d["neutral_pair"][i])
                stats[arm].update(
                    scored=1,
                    changed=int(changed),
                    added=int(sum(got & ~ref)),
                    lost=int(sum(~got & ref)),
                    win=int(got.all() and not ref.all()),
                    loss=int(ref.all() and not got.all()),
                    shortlisted=len(options),
                    first=int(sum(rank[options] == 1)),
                    affordable=int(afford),
                    gap_required=len(gap) if afford else 0,
                    gap_pool=len(options) if afford else 0,
                    gap_first=int(sum(rank[options] == 1)) if afford else 0,
                    gap_all=int(afford and len(options) == len(gap)),
                    gap_seen=int(sum(d[arm][i, options] <= 5)) if afford else 0,
                )
    assert all(
        (v["scored"], v["affordable"], v["gap_required"]) == (1733, 43, 59)
        for v in stats.values()
    )
    save(out / "shortlist.csv", [dict(arm=a, **v) for a, v in stats.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
