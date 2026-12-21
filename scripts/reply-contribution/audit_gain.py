"""Exploratory and label-dependent. Never used in selection."""

import ast
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from contribution import contribution, features, request
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def audit(s, x, out):
    c = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        short = {k for k in parents if len(docs[k]["content"].split(None, 12)) <= 12}
        c.update(replies=len(parents), short=len(short))
        qs = [q for items in ast.literal_eval(meta).values() for q in items]
        requests = json.loads((x / "queries" / (scope + ".json")).read_text())["reads"]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            d = dict(z)
        for i, (q, text) in enumerate(zip(qs, requests, strict=True)):
            linked = d["eligiblemask"][i]
            c.update(short_candidates=sum(bool(linked[pos[k]]) for k in short))
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, ix)
            if status not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            ctl = d["conditional"][i]
            gap = {k for k in want if ctl[pos[k]] > 5}
            query = request(text["text"])

            def points(k, query=query, docs=docs, parents=parents):
                return contribution(
                    query,
                    features(docs[parents[k]]["content"]),
                    features(docs[k]["content"]),
                )

            hits = {k: points(k) for k in gap if linked[pos[k]]}
            c.update(
                reachable=len(hits),
                positive=sum(v.total() > 0 for v in hits.values()),
                detail=sum(v.detail for v in hits.values()),
                direct=sum(v.direct for v in hits.values()),
                short_reachable=len(short & hits.keys()),
                over_cap=sum(fees[k] > 8000 for k in hits),
            )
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
            if price > min(space, 8000):
                continue
            c.update(
                feasible=1,
                all_positive=int(all(v.total() > 0 for v in hits.values())),
                needed=len(hits),
                taken=sum(bool(d["incrementheld"][i, pos[k]]) for k in gap),
                detail_sets=int(any(v.detail for v in hits.values())),
                direct_sets=int(any(v.direct for v in hits.values())),
            )
    assert (c["reachable"], c["feasible"]) == (1365, 43)
    save(out / "audit.csv", [dict(c)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
