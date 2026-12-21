"""Post-seal diagnostics only. A partial message gets no citation credit."""

import ast
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from protect import trade, votes
from read_review import snapshot


def audit(s, out):
    c = Counter()
    diag = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        reader, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        qs = [q for items in ast.literal_eval(meta).values() for q in items]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            d = dict(z)
        with np.load(
            s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")
        ) as seqs:
            orders = seqs["mention"]
        walks = json.loads((out / "walks" / (scope + ".json")).read_text())["reads"]
        for i, q in enumerate(qs):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            need = [pos[k] for k in want]
            ctl = d["conditional"][i]
            peak = d["peak"][i, need] <= 5
            whole = d["increment"][i, need] <= 5
            c.update(
                won=int(peak.all() and not whole.all()),
                lost=int(whole.all() and not peak.all()),
                extra=int((peak & ~whole).sum()),
                missing=int((whole & ~peak).sum()),
            )
            gap = {k for k in want if ctl[pos[k]] > 5}
            hits = {
                k: int(d["bonus"][i, pos[k]])
                for k in gap
                if d["eligiblemask"][i, pos[k]]
            }
            c.update(reachable=len(hits), positive=sum(v > 0 for v in hits.values()))
            if not gap or gap != hits.keys():
                continue
            price = sum(fees[k] for k in gap)
            space = (
                LIMIT
                - int(d["conditionalcost"][i, -1])
                + sum(
                    fees[k]
                    for k in parents
                    if ctl[pos[k]] == 5 and k not in want and parents[k] not in groups
                )
            )
            if price <= min(space, 8000):
                c.update(
                    feasible=1,
                    needed=len(gap),
                    all_positive=int(all(hits.values())),
                    selected=sum(bool(d["peakheld"][i, pos[k]]) for k in gap),
                    completed=int(peak.all()),
                )
                # Exploratory oracle after sealing. Prioritize only known missing citations.
                eligible = {k for k, j in pos.items() if d["eligiblemask"][i, j]}
                movable = {
                    k for k in parents if ctl[pos[k]] == 5 and parents[k] not in groups
                }
                ranks = votes([reader.keys[j] for j in orders[i]])
                pool = votes(walks[i]["pool"])
                guide = votes(
                    [k for k in pool if k in parents and ctl[pos[parents[k]]] <= 4]
                )
                values = {
                    k: ranks[parents[k]]
                    + pool.get(k, 0)
                    + guide.get(k, 0)
                    + 10000000 * int(d["bonus"][i, pos[k]])
                    for k in eligible | movable
                }
                full = sorted(
                    (k for k in eligible if d["bonus"][i, pos[k]]),
                    key=lambda k: (-values[k], k),
                )
                spare = LIMIT - int(d["conditionalcost"][i, 4])
                taken, _, _ = trade(full, movable, values, fees, spare, 8000)
                assert {pos[k] for k in taken} == set(np.flatnonzero(d["peakheld"][i]))
                isolated = [k for k in full if k in gap]
                chosen, drop, _ = trade(isolated, movable, values, fees, spare, 8000)
                protected, _, _ = trade(
                    isolated, movable - want, values, fees, spare, 8000
                )
                diag.update(
                    needed=len(gap),
                    zero=len(gap) - len(isolated),
                    top_one=len(gap & set(full[:1])),
                    top_ten=len(gap & set(full[:10])),
                    top_fifty=len(gap & set(full[:50])),
                    only_missing=len(chosen),
                    only_missing_complete=int(
                        set(chosen) == gap and want.isdisjoint(drop)
                    ),
                    also_pin_citations=len(protected),
                    also_pin_complete=int(set(protected) == gap),
                )
    save(out / "oracle.csv", [dict(diag)])
    assert (c["reachable"], c["feasible"], c["needed"]) == (1365, 43, 59)
    save(out / "gaps.csv", [dict(c)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
