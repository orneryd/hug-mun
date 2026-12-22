"""Post-seal assessment only. Source roles are properties of the reference list."""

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
from read_pairs import ARMS, CONTROLS, SOURCES
from read_review import snapshot


def run(s, previous, out, *, arms=ARMS, primary="owner"):
    prior = ("peak", "tight", "bound", "focused")
    score_exchange.run(
        s,
        previous,
        out,
        arms=prior + arms,
        controls=tuple(k for k in CONTROLS if k not in prior),
        primary=primary,
        compare=tuple(k for k in prior + arms if k != primary),
    )
    totals = defaultdict(Counter)
    roles = defaultdict(Counter)
    by_role = defaultdict(Counter)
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
            assert want
            actual = (
                "user"
                if not want.intersection(parents)
                else "both"
                if want - parents.keys()
                else "reply"
            )
            hint = SOURCES[d["roles"][i]]
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            possible = [pos[k] for k in gap if d["eligiblemask"][i, pos[k]]]
            room = (
                LIMIT
                - int(d["conditionalcost"][i, -1])
                + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5 and k not in want and parents[k] not in groups
                )
            )
            affordable = (
                bool(gap)
                and len(possible) == len(gap)
                and sum(fees[k] for k in gap) <= min(room, 8000)
            )
            roles[hint, actual].update(
                n=1,
                incomplete=int(bool(gap)),
                reachable=len(possible),
                affordable=int(affordable),
                changed=int(d[primary + "held"][i].any()),
            )
            for arm in arms:
                held = d[arm + "held"][i]
                got = d[arm][i]
                rank = d[arm + "rank"][i]
                assert np.all(rank[held] > 0)
                lost = sum(ctl[pos[k]] <= 5 and got[pos[k]] > 5 for k in want)
                useful = int(held[possible].sum())
                gain = bool(gap) and all(got[pos[k]] <= 5 for k in want)
                proposed = rank[possible]
                v = {
                    "n": 1,
                    "added": int(held.sum()),
                    "useful": useful,
                    "uncited": int(held.sum()) - useful,
                    "lost": lost,
                    "won": int(gain),
                    "lost_set": int(not gap and bool(lost)),
                    "eligible": len(possible),
                    "qualified": int((proposed > 0).sum()),
                    "affordable": int(affordable),
                    "required": len(possible) if affordable else 0,
                    "qualified_gap": int((proposed > 0).sum()) if affordable else 0,
                    "first": int((proposed == 1).sum()) if affordable else 0,
                    "top10": int(((proposed > 0) & (proposed <= 10)).sum())
                    if affordable
                    else 0,
                    "added_gap": useful if affordable else 0,
                    "completed": int(affordable and gain),
                    "different": int(not np.array_equal(got, d[primary][i])),
                }
                by_role[arm, hint].update(v)
                totals[arm].update(v)
    assert all(
        (r["n"], r["affordable"], r["required"]) == (1733, 43, 59)
        for r in totals.values()
    )
    save(out / "gaps.csv", [dict(arm=k, **v) for k, v in totals.items()])
    save(
        out / "roles.csv",
        [dict(hint=k, reference=j, **v) for (k, j), v in sorted(roles.items())],
    )
    save(
        out / "by_role.csv",
        [dict(arm=k, hint=j, **v) for (k, j), v in sorted(by_role.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
