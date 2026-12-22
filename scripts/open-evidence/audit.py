"""Diagnostic on sealed reads only. Never use reference addresses to route."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save


def audit(s, out):
    result = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "rows" / (scope + ".npz")) as z:
            assert list(docs) == z["ids"].tolist()
            original, continued, fees = z["tight"], z["resume"], z["fees"]
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            need = np.zeros(len(docs), bool)
            need[[pos[ix[j][0]] for j in flatten(raw)]] = True
            old = original[i]
            new = continued[i]
            added = new & ~old
            assert not (old & ~new).any()
            done = bool(new[need].all())
            gain = int(done and not old[need].all())
            for length in ("all", scope.split("-")[0]):
                result[length, "whole" if new.all() else "partial"].update(
                    n=1,
                    complete=int(done),
                    won=gain,
                    hits=int((need & new).sum()),
                    missing=int((need & ~new).sum()),
                    new_citations=int((added & need).sum()),
                    new_rows=int(added.sum()),
                    new_bytes=int(fees[added].sum()),
                    new_cited_bytes=int(fees[added & need].sum()),
                    total_bytes=int(fees[new].sum()),
                    history_bytes=int(fees.sum()),
                    expanded_no_hit=int(added.any() and not (need & added).any()),
                )
    assert sum(v["n"] for (k, _), v in result.items() if k == "all") == 1733
    save(
        out / "continuation.csv",
        [dict(length=k, delivery=d, **v) for (k, d), v in sorted(result.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
