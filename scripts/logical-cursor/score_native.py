"""Standalone scorer process. Reuse the frozen follow-up scorer with new arm names."""

import csv
import sys
from pathlib import Path

import continue_paths
import grade_paths
from beam import ARMS, CONTROLS

s, t, out = map(Path, sys.argv[1:])
continue_paths.POLICIES = CONTROLS + ARMS
grade_paths.run(s, out, out)
for name in ("coverage.csv", "delivery.csv"):
    with (out / name).open() as current, (t / "c" / name).open() as frozen:

        def retained(f):
            return sorted(
                tuple(row.values())
                for row in csv.DictReader(f)
                if row["arm"] in CONTROLS
            )

        assert retained(current) == retained(frozen)


def audit():
    import ast
    from collections import Counter

    import numpy as np
    from dialogue_pack import chats
    from dual_pack import flatten, sources
    from inventory import addresses
    from measure import save

    rows = []
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        questions = [q for lists in ast.literal_eval(meta).values() for q in lists]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            pos = {k: j for j, k in enumerate(docs)}
            for arm in ("ordinary", "conditional", "episode"):
                counts = Counter()
                for q, mask, d in zip(questions, z["local"], z[arm], strict=True):
                    if not mask.any():
                        counts["unbound"] += 1
                        continue
                    counts["bound"] += 1
                    if not np.all(d[mask] <= 5):
                        counts["local_gap"] += 1
                        continue
                    counts["local_closed"] += 1
                    ids = q.get("source_chat_ids")
                    status, _ = sources(ids, ix)
                    if status not in ("valid", "nonuser") or not flatten(ids):
                        counts["unscored"] += 1
                        continue
                    needed = [pos[ix[x][0]] for x in flatten(ids)]
                    counts["scored"] += 1
                    counts["outside"] += int(not np.all(mask[needed]))
                    counts["missing"] += int(not np.all(d[needed] <= 5))
                rows.append((arm, counts))
    names = (
        "bound",
        "unbound",
        "local_gap",
        "local_closed",
        "unscored",
        "scored",
        "outside",
        "missing",
    )
    totals = []
    for arm in ("ordinary", "conditional", "episode"):
        counts = sum((c for a, c in rows if a == arm), Counter())
        assert counts["bound"] + counts["unbound"] == 2000
        totals.append(dict(arm=arm, **{k: counts[k] for k in names}))
    save(out / "local.csv", totals)


audit()
