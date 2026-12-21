"""Post hoc measurement of overdelivery and unmapped references at two stopping points."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from topics import PAGE


def audit(s, prior, out):
    counts = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        name = scope + ".json"
        ix, docs = addresses(ts)
        fees = {
            k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
            for k, t in docs.items()
        }
        users = {k for k, t in docs.items() if t["role"] == "user" and fees[k] <= PAGE}
        rows = json.loads((out / "pages" / name).read_text())
        packets = json.loads((prior / "pages" / name).read_text())
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for row, packet, (cat, q) in zip(rows, packets, tasks, strict=True):
            base = set(packet["first"] + packet["more"]["direct"])
            ordered = [k for page in row["first"] for k in page]
            n = len(users - base)
            assert set(ordered[:n]) == users - base
            for cut, keys in (
                ("users", ordered[:n]),
                ("128", [k for page in row["first"][:127] for k in page]),
            ):
                seen = base.union(keys)
                raw = q.get("source_chat_ids")
                status, _ = sources(raw, ix)
                mapped = status in ("valid", "nonuser")
                opts = (
                    [set(ix[i]) for i in set(flatten(raw))]
                    if mapped or status == "ambiguous"
                    else []
                )
                need = set().union(*opts) if mapped else set()
                for g in ("all", cat):
                    counts[cut, g, status].update(
                        n=1,
                        returned=len(seen),
                        bytes=sum(fees[k] for k in seen),
                        possible=len(docs),
                        missing_users=sum(
                            t["role"] == "user" and k not in seen
                            for k, t in docs.items()
                        ),
                        required=len(need),
                        hits=len(seen & need),
                        complete=int(mapped and need <= seen),
                        all_options=int(
                            status == "ambiguous" and all(o <= seen for o in opts)
                        ),
                        one_each=int(
                            status == "ambiguous" and all(o & seen for o in opts)
                        ),
                    )
    save(
        out / "excess.csv",
        [dict(cut=c, group=g, status=s, **v) for (c, g, s), v in counts.items()],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
