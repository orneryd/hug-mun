"""Post-selection only. Inspect whether a timeline lock prevented the added list."""

import ast
import sys
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from select_joint import graph, load, snapshot, verified


def audit(s, x, timelines, out):
    rows = iter(load(out / "trace.json"))
    findings = []
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as f:
            short, relaxed, both = f["tight"], f["pair_keep"], f["joint"]
        for i, q in enumerate(
            q for group in ast.literal_eval(meta).values() for q in group
        ):
            row = next(rows)
            assert (scope, i) == (row["scope"], row["i"])
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            required = {ix[j][0] for j in flatten(raw)}
            ids = [pos[k] for k in required]
            if not (relaxed[i, ids] <= 5).all() or (both[i, ids] <= 5).all():
                continue
            _, docs, _, _, _, fees = snapshot(s, scope, ts)
            name = scope + ".json"
            edges = graph(
                set(docs),
                verified(x, name, load(x / "walks" / name)),
                load(timelines / "streams" / name),
            )
            key, moved, lost = row["choices"]["pair_keep"]
            old = {k for k, j in pos.items() if short[i, j] <= 5}
            neighbors = {
                p
                for k in lost
                for kind, p in edges.get(k, ())
                if kind == "timeline" and p in old
            }
            findings.append(
                {
                    "required": len(required),
                    "missing": len(required - old),
                    "new_bytes": fees[key],
                    "moved": len(moved),
                    "removed": len(lost),
                    "removed_bytes": sum(fees[k] for k in lost),
                    "removed_required": len(set(lost) & required),
                    "prior_timeline_neighbors": len(neighbors),
                    "cited_neighbors": len(neighbors & required),
                    "both_fallback": int(row["choices"]["joint"][0] is None),
                }
            )
    assert next(rows, None) is None
    save(out / "ordering_gain.csv", findings)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
