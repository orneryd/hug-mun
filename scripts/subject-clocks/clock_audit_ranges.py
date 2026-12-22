"""Diagnostic after sealing. Generation metadata is never retrieval input."""

import ast
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from date_roles import query
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from read_review import snapshot
from select_clocks import ARMS


def audit(s, out):
    totals = defaultdict(Counter)
    sizes = defaultdict(list)
    whole = defaultdict(Counter)
    for name, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        _, _, _, _, _, fees = snapshot(s, name, ts)
        charges = np.array([fees[k] for k in docs])
        with np.load(out / "rows" / (name + ".npz")) as f:
            data = dict(f)
        assert list(docs) == data["ids"].tolist()
        for i, (cat, q) in enumerate(
            (cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs
        ):
            for arm in ARMS:
                row = data[arm][i]
                whole[arm].update(
                    n=1,
                    whole=int(row.all()),
                    changed=int(not np.array_equal(row, data["both"][i])),
                    different_from_dual=int(not np.array_equal(row, data["dual"][i])),
                )
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            p = query(q["question"])
            if not p:
                continue
            assert data["kind"][i] == p.axis
            ids = {ix[j][0] for j in flatten(raw)}
            for arm in ARMS:
                row = data[arm][i]
                missing = {k for k in ids if not row[pos[k]]}
                readable = tagged = inside = 0
                for k in missing:
                    tag = str(docs[k].get("time_anchor") or "").strip()
                    if not tag:
                        continue
                    tagged += 1
                    try:
                        stamp = datetime.strptime(tag, "%B-%d-%Y").date()
                    except ValueError:
                        continue
                    readable += 1
                    inside += int(p.bounds[0] <= stamp <= p.bounds[1])
                for panel in ("all", cat):
                    c = totals[panel, arm]
                    c.update(
                        n=1,
                        complete=int(not missing),
                        missing=len(missing),
                        tagged=tagged,
                        readable=readable,
                        inside=inside,
                        rows=int(row.sum()),
                        added=int((row & ~data["both"][i]).sum()),
                        available=len(row),
                        bytes=int(charges[row].sum()),
                        available_bytes=int(charges.sum()),
                        at_least90=int(row.mean() >= 0.90),
                        at_least99=int(row.mean() >= 0.99),
                        whole=int(row.all()),
                    )
                    sizes[panel, arm].append(row.mean())
    save(
        out / "range_cost.csv",
        [
            dict(
                panel=p,
                arm=a,
                **v,
                median_pct=round(100 * float(np.median(sizes[p, a])), 3),
            )
            for (p, a), v in sorted(totals.items())
        ],
    )
    save(out / "whole.csv", [dict(arm=a, **v) for a, v in whole.items()])
    counts = Counter(r[2] for r in json.loads((out / "spans.json").read_text()))
    save(
        out / "proposals.csv",
        [{"axis": a, "spans": counts[a]} for a in ("event", "report")],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
