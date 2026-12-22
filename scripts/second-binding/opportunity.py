"""Exploratory, post-seal decomposition of the remaining gap. No selection changes."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from read_review import snapshot
from second_read import LIMIT, load


def run(s, out):
    rows = iter(load(out / "trace.json"))
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, _, fees = snapshot(s, scope, ts)
        assert set(parents) == {k for k, v in docs.items() if v["role"] == "assistant"}
        assert all(v["role"] == "user" for k, v in docs.items() if k not in parents)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as data:
            depth = data["tight"]
            paid = data["tightcost"][:, 4]
            eligible = data["eligiblemask"]
        for i, (kind, q) in enumerate(
            (kind, q) for kind, qs in ast.literal_eval(meta).items() for q in qs
        ):
            r = next(rows)
            assert (r["scope"], r["i"]) == (scope, i)
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            gap = {ix[j][0] for j in flatten(raw) if depth[i, pos[ix[j][0]]] > 5}
            hits = gap & r["hits"].keys()
            available = {k for k in gap if eligible[i, pos[k]]}
            affordable = {k for k in available if fees[k] <= 2000}
            fit = {k for k in affordable if fees[k] <= LIMIT - paid[i]}
            for key in ("all", kind):
                totals[key].update(
                    n=1,
                    incomplete=int(bool(gap)),
                    missing=len(gap),
                    user=sum(k not in parents for k in gap),
                    reply=sum(k in parents for k in gap),
                    eligible=len(available),
                    under_cap=len(affordable),
                    fits=len(fit),
                    proposed=len(hits),
                    proposed_under_cap=len(hits & affordable),
                    proposed_fits=len(hits & fit),
                    single_gap=int(len(gap) == 1),
                    single_eligible=int(len(gap) == 1 and gap <= available),
                    single_fit=int(len(gap) == 1 and gap <= fit),
                    single_under_cap=int(len(gap) == 1 and gap <= affordable),
                    single_user=int(len(gap) == 1 and not gap.intersection(parents)),
                    single_user_under_cap=int(
                        len(gap) == 1
                        and not gap.intersection(parents)
                        and sum(fees[k] for k in gap) <= 2000
                    ),
                    single_user_room=int(
                        len(gap) == 1
                        and not gap.intersection(parents)
                        and sum(fees[k] for k in gap) <= min(2000, LIMIT - paid[i])
                    ),
                    single_fits_empty_page=int(
                        len(gap) == 1 and sum(fees[k] for k in gap) <= LIMIT
                    ),
                    single_proposed=int(len(gap) == 1 and gap <= hits),
                    single_proposed_fit=int(len(gap) == 1 and gap <= hits & fit),
                )
    assert totals["all"]["n"] == 1733 and next(rows, None) is None
    save(out / "opportunity.csv", [dict(kind=k, **v) for k, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
