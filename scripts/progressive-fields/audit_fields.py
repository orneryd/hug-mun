"""Post-selection diagnostics only. Never expose the citation count to retrieval."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from schedule_reads import FIELDS


def audit(s, out):
    totals = defaultdict(Counter)
    for history, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: j for j, k in enumerate(docs)}
        with np.load(out / "order" / (history + ".npz")) as z:
            assert z["ids"].tolist() == list(docs)
            ranks = z["dynamic"]
            details = z["meta"]
        for row, info, q in zip(
            ranks,
            details,
            (q for qs in ast.literal_eval(meta).values() for q in qs),
            strict=True,
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            need = {ix[j][0] for j in flatten(raw)}
            at = row[[pos[k] for k in need]]
            goal, _total, _count, stop, _left, steps = map(int, info[:6])
            bins = [
                (
                    "citations",
                    "one"
                    if len(need) == 1
                    else "two"
                    if len(need) == 2
                    else "three_or_more",
                ),
                ("requested", str(goal.bit_count())),
            ]
            bins.extend(("field", f) for i, f in enumerate(FIELDS) if goal & (1 << i))
            for typ, level in bins:
                totals[typ, level].update(
                    n=1,
                    complete=int(at.all()),
                    filled=int(stop > 0),
                    complete_when_filled=int(
                        bool(stop) and at.all() and at.max() <= stop
                    ),
                    would_break=int(bool(stop) and at.all() and at.max() > stop),
                    multi_step=int(steps > 1),
                )
    assert sum(v["n"] for (k, _), v in totals.items() if k == "citations") == 1733
    save(
        out / "stopping.csv",
        [dict(category=k, level=z, **v) for (k, z), v in sorted(totals.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
