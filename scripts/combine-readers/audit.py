"""Exploratory after grading. Never used by selection. Only aggregate counts leave scratch."""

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
from merge_reader import retain, signal
from owner_rank import correction, extract, question, side
from preference import LIMIT
from read_review import snapshot


def audit(s, x, out):
    totals = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        entries = json.loads((x / "queries" / (scope + ".json")).read_text())["reads"]
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = {
                a: f[a]
                for a in (
                    "conditional",
                    "conditionalcost",
                    "eligiblemask",
                    "tight",
                    "tightcost",
                    "tightheld",
                    "neutral_pair",
                    "neutral_pairheld",
                    "combined",
                )
            }
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            need = {ix[j][0] for j in flatten(raw)}
            ctl = d["conditional"][i]
            missing = {k for k in need if ctl[pos[k]] > 5}
            if not missing or not all(d["eligiblemask"][i, pos[k]] for k in missing):
                continue
            movable = {
                k
                for k in parents
                if ctl[pos[k]] == 5 and parents[k] not in groups and k not in need
            }
            room = (
                LIMIT - int(d["conditionalcost"][i, 4]) + sum(fees[k] for k in movable)
            )
            if sum(fees[k] for k in missing) > min(room, 8000):
                continue
            totals["gaps"] += 1
            query = question(entries[i]["text"])

            def features(k, query=query, docs=docs, parents=parents):
                return signal(
                    *(
                        side(query, extract(docs[j]["content"], query.words))
                        for j in (parents[k], k)
                    )
                )

            for k in missing:
                f = features(k)
                bucket = (
                    "qualifies"
                    if f.qualifies
                    else "no_overlap"
                    if not f.weak
                    else "no_matching_detail"
                    if not f.right
                    else "too_few"
                )
                totals[bucket] += 1
                totals["proposed_" + bucket] += int(
                    d["tightheld"][i, pos[k]] or d["neutral_pairheld"][i, pos[k]]
                )

            def complete(a, d=d, i=i, pos=pos, need=need):
                return all(d[a][i, pos[k]] <= 5 for k in need)

            if complete("neutral_pair") and not complete("combined"):
                totals["unmerged"] += 1
                extra = {k for k in need if d["tight"][i, pos[k]] > 5}
                incoming = sum(fees[k] for k in extra)
                spent = sum(fees[k] for k in docs if d["tightheld"][i, pos[k]])
                free = LIMIT - int(d["tightcost"][i, 4])
                usable = {
                    k
                    for k in movable
                    if d["tight"][i, pos[k]] == 5 and not correction(docs[k]["content"])
                }
                totals.update(
                    outside_bids=int(
                        not all(d["neutral_pairheld"][i, pos[k]] for k in extra)
                    ),
                    over_cap=int(spent + incoming > 8000),
                    fits_spare=int(incoming <= free),
                    fits_guard=int(
                        incoming
                        <= free
                        + sum(
                            fees[k]
                            for k in usable
                            if not retain("combined", features(k))
                        )
                    ),
                    fits_relaxed=int(incoming <= free + sum(fees[k] for k in usable)),
                )
    assert (
        totals["gaps"] == 43
        and sum(
            totals[a]
            for a in ("qualifies", "no_overlap", "no_matching_detail", "too_few")
        )
        == 59
    )
    save(out / "audit.csv", [dict(sorted(totals.items()))])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
