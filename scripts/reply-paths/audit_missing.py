"""Reference-aware diagnostic only. Never return any address to a selector."""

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


def audit(s, prior, out):
    counts = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        loc = {k: i for i, k in enumerate(docs)}
        ix, _ = addresses(ts)
        walks = json.loads((prior / "walks" / (scope + ".json")).read_text())["reads"]
        with np.load(prior / "depth" / (scope + ".npz")) as z:
            depth = z["reports"]
        questions = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for (cat, q), row, w in zip(questions, depth, walks, strict=True):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, ix)
            if status not in ("valid", "nonuser"):
                continue
            missing = {ix[x][0] for x in flatten(raw) if row[loc[ix[x][0]]] == 255}
            if not missing:
                continue
            replies = missing & parents.keys()
            known = {k for k in replies if row[loc[parents[k]]] < 255}
            linked = known | set(w["pool"])
            closed = missing.copy()
            for k in missing:
                closed.update(
                    x for x in groups.get(parents.get(k, k), ()) if row[loc[x]] == 255
                )
            for label in ("all", cat):
                counts[label].update(
                    incomplete=1,
                    one_missing=int(len(missing) == 1),
                    missing=len(missing),
                    replies=len(replies),
                    parent_initial=sum(row[loc[parents[k]]] == 0 for k in replies),
                    parent_visible=len(known),
                    parent_unseen=len(replies - known),
                    visible_or_pool=len(replies & linked),
                    only_replies=int(replies == missing),
                    all_parents=int(known == missing),
                    all_linked=int(missing <= linked),
                    over_payload=int(sum(fees[k] for k in closed) > 32000),
                )
    save(out, [dict(category=a, **v) for a, v in counts.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
