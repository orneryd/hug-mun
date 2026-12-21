"""Exploratory post-selection inspection of feasible gaps and lost source identities."""

import ast
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from contribution import request
from cover import project, signals
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from preference import LIMIT
from read_review import snapshot


def audit(s, x, out):
    counts = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as z:
            ctl, cover, eligible = (
                z[k] for k in ("conditional", "cover", "eligiblemask")
            )
            costs = z["conditionalcost"]
        questions = json.loads((x / "queries" / (scope + ".json")).read_text())["reads"]
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            gap = {k for k in want if ctl[i, pos[k]] > 5}
            lost = {k for k in want - gap if cover[i, pos[k]] > 5}
            feasible = False
            if gap and all(eligible[i, pos[k]] for k in gap):
                space = (
                    LIMIT
                    - int(costs[i, -1])
                    + sum(
                        fees[k]
                        for k in parents
                        if ctl[i, pos[k]] == 5
                        and k not in want
                        and parents[k] not in groups
                    )
                )
                feasible = sum(fees[k] for k in gap) <= min(space, 8000)
            if not (feasible or lost):
                continue
            query = request(questions[i]["text"])
            cache = {}

            def fields(k, cache=cache, query=query, docs=docs):
                if k not in cache:
                    cache[k] = signals(query, project(docs[k]["content"], query[0]))
                return cache[k]

            if feasible:
                old_fields = set()
                old_values = set()
                for k, j in pos.items():
                    if ctl[i, j] <= 5:
                        f, v = fields(k)
                        old_fields.update(f)
                        old_values.update(v)
                needed = [fields(k) for k in gap]
                counts.update(
                    feasible=1,
                    missing=len(gap),
                    no_match=sum(not f for f, v in needed),
                    new_field=sum(bool(f - old_fields) for f, v in needed),
                    new_value_only=sum(
                        bool(v - old_values) and not f - old_fields for f, v in needed
                    ),
                    all_new=int(all(bool(f - old_fields) for f, v in needed)),
                )
            if lost:
                survivors = [fields(k) for k, j in pos.items() if cover[i, j] <= 5]
                for k in lost:
                    f, v = fields(k)
                    assert f <= set().union(
                        *(w for w, a in survivors)
                    ) and v <= set().union(*(a for w, a in survivors))
                    counts.update(
                        lost=1,
                        unrepresented=int(not f),
                        had_values=int(bool(v)),
                        one_substitute=int(
                            bool(f) and any(f <= w and v <= a for w, a in survivors)
                        ),
                    )
    save(out / "audit.csv", [dict(counts)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
