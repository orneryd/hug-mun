"""Only after sealing, compare the unconstrained question against local closure."""

import ast
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import continue_paths
import grade_paths
import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from entity_rank import ARMS, CONTROLS
from grade_cursor import bootstrap
from inventory import addresses
from measure import save


def audit(s, out):
    counts = defaultdict(Counter)
    hist = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        questions = [q for qs in ast.literal_eval(meta).values() for q in qs]
        with np.load(out / "depth" / (scope + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            pos = {k: j for j, k in enumerate(docs)}
            ctl = z["conditional"] <= 5
            for a in ARMS:
                c = counts[a]
                for q, mask, now, before in zip(
                    questions, z[a + "mask"], z[a] <= 5, ctl, strict=True
                ):
                    raw = q.get("source_chat_ids")
                    status, _ = sources(raw, ix)
                    if status not in ("valid", "nonuser") or not flatten(raw):
                        continue
                    need = [pos[ix[x][0]] for x in set(flatten(raw))]
                    after = bool(now[need].all())
                    old = bool(before[need].all())
                    gain = int(after) - int(old)
                    hist[scope]["full", a, "conditional"] += gain
                    closed = bool(mask.any() and now[mask].all())
                    missed = [j for j in need if not before[j]]
                    c.update(
                        scored=1,
                        bound=int(mask.any()),
                        delivered=int(closed),
                        outside=int(closed and not mask[need].all()),
                        still_missing=int(closed and not after),
                        won=int(gain > 0),
                        lost=int(gain < 0),
                        missing_before=len(missed),
                        missing_inside=int(mask[missed].sum()),
                        possible_sets=int(bool(missed) and mask[missed].all()),
                        new_hits=int(now[missed].sum()),
                        lost_hits=int((before[need] & ~now[need]).sum()),
                    )
    assert all(
        c["scored"] == 1733 and c["missing_before"] == 2250 for c in counts.values()
    )
    save(out / "local.csv", [dict(arm=k, **v) for k, v in counts.items()])
    dest = out / "relative"
    dest.mkdir()
    bootstrap(hist, dest)


def run(s, w, out):
    continue_paths.POLICIES = CONTROLS + ARMS
    grade_paths.run(s, out, out)
    for file in ("coverage.csv", "delivery.csv"):

        def retained(f):
            return sorted(
                tuple(v.values()) for v in csv.DictReader(f) if v["arm"] in CONTROLS
            )

        with (w / file).open() as old, (out / file).open() as new:
            assert retained(old) == retained(new)
    audit(s, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
