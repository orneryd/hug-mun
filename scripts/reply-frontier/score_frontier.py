"""After freezing the selection, separate opportunity from actual release."""

import ast
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import score_exchange
from dialogue_pack import chats
from dual_pack import flatten, sources
from frontier import ARMS, CONTROLS
from inventory import addresses
from measure import save


def run(s, x, out):
    score_exchange.run(
        s,
        x,
        out,
        arms=ARMS,
        controls=CONTROLS,
        primary="protected",
        compare=("narrow", "no_guide", "compact", "slack", "unprotected"),
    )
    totals = Counter()
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: j for j, k in enumerate(docs)}
        questions = [q for qs in ast.literal_eval(meta).values() for q in qs]
        walks = json.loads((x / "walks" / (scope + ".json")).read_text())
        parents = {k: u for u, k in walks["pairs"]}
        with np.load(out / "depth" / (scope + ".npz")) as z:
            d = dict(z)
        for i, (q, walk) in enumerate(zip(questions, walks["reads"], strict=True)):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, ix)
            if status not in ("valid", "nonuser"):
                continue
            ctl = d["conditional"][i]
            missing = {ix[j][0] for j in flatten(raw) if ctl[pos[ix[j][0]]] > 5}
            if not missing:
                continue
            linked = {k for k in missing if k in parents and ctl[pos[parents[k]]] <= 4}
            assert linked == {k for k in missing if d["eligiblemask"][i, pos[k]]}
            guide = {k for k in linked if d["guidedmask"][i, pos[k]]}
            old = linked & (set(walk["direct"]) | set(walk["pool"]))
            new = {k for k in linked if d["protectedheld"][i, pos[k]]}
            totals.update(
                incomplete=1,
                missing=len(missing),
                linked=len(linked),
                old=len(old),
                guided=len(guide),
                recovered=len(new),
                beyond_old=len(new - old),
                recoverable_sets=int(missing == linked),
                from_pool_sets=int(missing == guide),
                no_outstanding_original_gaps=int(missing == new),
            )
    assert totals["linked"] == 1365 and totals["recoverable_sets"] == 154
    save(out / "funnel.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
