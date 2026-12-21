"""Reference-only opportunity counts. No addresses returned to selection."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from read_review import snapshot


def audit(s, out):
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        loc = {k: i for i, k in enumerate(docs)}
        questions = [q for qs in ast.literal_eval(meta).values() for q in qs]
        walks = json.loads((out / "walks" / (scope + ".json")).read_text())["reads"]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            for q, w, d, held in zip(
                questions, walks, z["conditional"], z["exchangeheld"], strict=True
            ):
                raw = q.get("source_chat_ids")
                status, _ = sources(raw, ix)
                if status not in ("valid", "nonuser"):
                    continue
                missing = {ix[x][0] for x in flatten(raw) if d[loc[ix[x][0]]] > 5}
                if not missing:
                    continue
                replies = missing & parents.keys()
                related = {k for k in replies if d[loc[parents[k]]] <= 5}
                actual = set(w["direct"]) | set(w["pool"])
                for a, pool in (
                    ("guided", set(w["guided"])),
                    ("direct", set(w["direct"])),
                    ("pool", set(w["pool"])),
                    ("combined", actual),
                    (
                        "all_parents_before",
                        {k for k in replies if d[loc[parents[k]]] <= 4},
                    ),
                    ("all_parents_after", related),
                ):
                    hit = related & pool
                    due = set()
                    for k in hit:
                        u = parents[k]
                        due.update((k, u))
                        due.update(groups.get(u, ()))
                    price = sum(fees[k] for k in due if d[loc[k]] > 4)
                    totals[a].update(
                        incomplete=1,
                        linked=len(related),
                        nominated=len(hit),
                        held=sum(bool(held[loc[k]]) for k in hit),
                        opportunity=int(related == missing),
                        sets=int(hit == missing),
                        fits_reserve=int(hit == missing and price <= 8000),
                    )
    assert (
        totals["all_parents_after"]["sets"] == 159
        and totals["combined"]["linked"] == 1381
    )
    save(out / "opportunity.csv", [dict(channel=a, **v) for a, v in totals.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
