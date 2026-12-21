"""Run the frozen grader and pair deliveries on scorable sets after sealing."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import score_exchange
from contribution import request
from cover import project, signals
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot

from replay_beam import ARMS, CONTROLS, TRIALS


def run(s, u, out, x):
    score_exchange.run(
        s,
        u,
        out,
        arms=ARMS,
        controls=CONTROLS,
        primary="bound",
        compare=tuple(a for a in ARMS if a != "bound"),
    )
    audit(s, x, out)


def audit(s, x, out):
    """Post hoc. Label-aware upper bounds only. Never used for retrieval."""
    counts = Counter()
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
            if feasible:
                text = json.loads((x / "queries" / (scope + ".json")).read_text())[
                    "reads"
                ][i]["text"]
                query = request(text)
                shown = {k for k in docs if ctl[pos[k]] <= 5}
                fields = {
                    k: signals(query, project(docs[k]["content"], query[0]))[0]
                    for k in shown | gap
                }
                covered = set().union(*(fields[k] for k in shown))
                fresh = {k for k in gap if fields[k] - covered}
                untouched = {k for k in gap if not fields[k]}
                free = LIMIT - int(d["conditionalcost"][i, -1])
                room = free + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5
                    and k not in want
                    and parents[k] not in groups
                    and not fields[k]
                )
                fits = sum(fees[k] for k in gap) <= room
                counts.update(
                    questions=1,
                    missing=len(gap),
                    no_match=len(untouched),
                    redundant=len(gap) - len(untouched) - len(fresh),
                    fresh=len(fresh),
                    any_gain=int(bool(fresh)),
                    all_gain=int(fresh == gap),
                    fits_pinned=int(fits),
                    both=int(fits and fresh == gap),
                )
            prior = d["cover"][i, need] <= 5
            before = ctl[need] <= 5
            for a in ("peak", "tight") + TRIALS:
                seen = d[a][i, need] <= 5
                c = totals[a]
                c.update(
                    n=1,
                    saved_from_union=int((before & ~prior & seen).sum()),
                    newly_displaced=int((before & prior & ~seen).sum()),
                    kept_additions=int((~before & prior & seen).sum()),
                    extra_additions=int((~before & ~prior & seen).sum()),
                    exact_pin_diff=int(
                        not np.array_equal(seen, d["pinned"][i, need] <= 5)
                    ),
                    won_vs_union=int(seen.all() and not prior.all()),
                    lost_vs_union=int(prior.all() and not seen.all()),
                    added_vs_union=int((seen & ~prior).sum()),
                    missing_vs_union=int((prior & ~seen).sum()),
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
    assert counts["questions"] == 43 and counts["missing"] == 59
    save(out / "opportunity.csv", [dict(counts)])
    save(out / "gaps.csv", [dict(arm=a, **v) for a, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
