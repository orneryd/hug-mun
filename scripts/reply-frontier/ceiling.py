"""Post-score only. Ignore rank, retain all cited rows and compute an oracle bound."""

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
from read_review import snapshot


def audit(s, x, out):
    counts = Counter()
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: j for j, k in enumerate(docs)}
        qs = [q for items in ast.literal_eval(meta).values() for q in items]
        walks = json.loads((x / "walks" / (scope + ".json")).read_text())["reads"]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            for q, w, d, bill, linked in zip(
                qs,
                walks,
                z["conditional"],
                z["conditionalcost"],
                z["eligiblemask"],
                strict=True,
            ):
                raw = q.get("source_chat_ids")
                status, _ = sources(raw, ix)
                if status not in ("valid", "nonuser"):
                    continue
                want = {ix[j][0] for j in flatten(raw)}
                gap = {k for k in want if d[pos[k]] > 5}
                if not gap or not all(linked[pos[k]] for k in gap):
                    continue
                # Missing replies' parents and dispute groups were paid on earlier pages.
                assert all(d[pos[parents[k]]] <= 4 for k in gap)
                price = sum(fees[k] for k in gap)
                space = (
                    LIMIT
                    - int(bill[-1])
                    + sum(
                        fees[k]
                        for k in parents
                        if d[pos[k]] == 5 and k not in want and parents[k] not in groups
                    )
                )
                narrow = gap <= (set(w["direct"]) | set(w["pool"]))
                counts.update(
                    all_linked=1,
                    within_cap=int(price <= 8000),
                    feasible=int(price <= min(space, 8000)),
                    compact=int(price <= min(space, 2000)),
                    narrow_feasible=int(narrow and price <= min(space, 8000)),
                    space_only=int(price <= space),
                )
    assert counts["all_linked"] == 154
    save(out / "ceiling.csv", [dict(counts)])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
