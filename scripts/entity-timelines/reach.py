"""Post-score address audit. No ranking or budget claim."""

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


def run(s, out):
    totals = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        questions = [q for qs in ast.literal_eval(meta).values() for q in qs]
        walks = json.loads((out / "walks" / (scope + ".json")).read_text())
        streams = json.loads((out / "streams" / (scope + ".json")).read_text())
        all_keys = {k for row in streams for k in row["ids"]}
        pairs = dict(walks["pairs"])
        replies = set(pairs.values())
        with np.load(out / "depth" / (scope + ".npz")) as z:
            ids = z["ids"]
            assert ids.tolist() == list(docs)
            for q, d, mask in zip(
                questions, z["conditional"], z["entitymask"], strict=True
            ):
                raw = q.get("source_chat_ids")
                status, _ = sources(raw, ix)
                if status not in ("valid", "nonuser"):
                    continue
                visible = set(ids[d <= 5])
                missed = {ix[x][0] for x in flatten(raw)} - visible
                if not missed:
                    continue
                chosen = set(ids[mask])
                for group, keys in (
                    ("chosen", chosen),
                    ("all_keys", all_keys),
                    ("delivered", visible),
                    ("inventory", set(docs)),
                ):
                    links = {pairs[k] for k in keys if k in pairs}
                    reach = missed & (keys | links)
                    totals[group].update(
                        incomplete=1,
                        missing=len(missed),
                        reports=len(missed - replies),
                        replies=len(missed & replies),
                        reachable_reports=len((keys & missed) - replies),
                        via_parent=len(links & missed),
                        sets_reachable=int(reach == missed),
                    )
    save(out / "diagnostic.csv", [dict(group=k, **v) for k, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
