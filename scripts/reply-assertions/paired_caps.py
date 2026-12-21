"""Exploratory comparison of two small allowances after sealing. No source text output."""

import ast
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save


def compare(s, out):
    changes = Counter()
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: j for j, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as z:
            baseline, earlier, current = (
                z[k] for k in ("conditional", "small", "tight")
            )
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser"):
                continue
            need = [pos[ix[j][0]] for j in set(flatten(raw))]
            assert need
            old, a, b = (
                bool((depth[i, need] <= 5).all())
                for depth in (baseline, earlier, current)
            )
            changes.update(
                n=1,
                both=int(a and b),
                neither=int(not a and not b),
                earlier_only=int(a and not b),
                current_only=int(b and not a),
                earlier_gain=int(a and not old),
                current_gain=int(b and not old),
                shared_gain=int(a and b and not old),
                earlier_loss=int(old and not a),
                current_loss=int(old and not b),
            )
    assert changes["n"] == 1733
    save(out / "small_caps.csv", [dict(changes)])


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
