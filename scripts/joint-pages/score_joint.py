"""Open labels after sealing. Measure delivered evidence and optimistic spare bytes."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import score_exchange
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from joint_reports import grade_reports
from measure import save
from select_joint import ARMS, HEADER, load, snapshot


def run(s, src, out, w):
    historical = ("tight", "guarded", "strict")
    score_exchange.run(
        s,
        src / "trial",
        out,
        arms=(*historical, *ARMS),
        controls=("reports", "ordinary", "conditional"),
        primary="joint",
        compare=(*historical, *ARMS[1:]),
    )
    grade_reports(w, out)
    stats = defaultdict(Counter)
    gaps = defaultdict(Counter)
    rows = iter(load(out / "trace.json"))
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as data:
            d = dict(data)
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            row = next(rows)
            assert (row["scope"], row["i"]) == (scope, i)
            depth = d["tight"][i]
            for a in ARMS:
                target = d[a][i]
                assert np.array_equal(np.minimum(depth, 4), np.minimum(target, 4))
                assert np.all(~d[a + "held"][i] | d["unionoffers"][i])
                assert np.all(~d["tightheld"][i] | (target <= 5))
                if a in ("joint_keep", "last_keep"):
                    assert np.all((depth > 5) | (target <= 5))
                if a.startswith("last"):
                    assert np.array_equal(target <= 4, depth <= 4)
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            required = {ix[j][0] for j in flatten(raw)}
            ids = [pos[k] for k in required]
            old = depth[ids] <= 5
            gap = {k for k in required if depth[pos[k]] > 5}
            if gap:
                count = gaps["single" if len(gap) == 1 else "multiple"]
                count.update(n=1, missing=len(gap))
                costs = list(map(int, d["tightcost"][i, 3:]))
                header = costs[1] - sum(
                    fees[k] for k, j in pos.items() if depth[j] == 5
                )
                for k in sorted(gap):
                    if not d["unionoffers"][i, pos[k]]:
                        continue
                    count["offered"] += 1
                    group = set(groups.get(parents.get(k, k), ()))
                    if sum(fees[j] for j in group | {k} if depth[pos[j]] > 4) > 2000:
                        continue
                    bill = sum(fees[j] for j in group | {k} if depth[pos[j]] > 5)
                    if group:
                        bill += HEADER[1] - header
                    count.update(
                        under_cap=1,
                        last_room=int(bill + costs[1] <= 32000),
                        combined_room=int(bill + sum(costs) <= 64000),
                        joint_hit=int(d["joint"][i, pos[k]] <= 5),
                        strict_hit=int(d["joint_keep"][i, pos[k]] <= 5),
                    )
            for a in (*historical, *ARMS):
                now = d[a][i, ids] <= 5
                stats[a].update(
                    scored=1,
                    added=int((now & ~old).sum()),
                    lost=int((old & ~now).sum()),
                    won=int(now.all() and not old.all()),
                    lost_sets=int(old.all() and not now.all()),
                    changed=int(not np.array_equal(d[a][i], depth)),
                )
    assert next(rows, None) is None and all(v["scored"] == 1733 for v in stats.values())
    save(out / "vs_compact.csv", [dict(arm=a, **v) for a, v in stats.items()])
    save(out / "spare.csv", [dict(gap=a, **v) for a, v in gaps.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
