"""Preserve reply and time cues. Only anonymous aggregate counts leave the grader."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from extend import grade
from measure import save
from page import Reader

from inventory import addresses
from select_claims import delay


def disclosure(s, out):
    counts = Counter()
    folder = out / "whole"
    folder.mkdir()
    for k, ts, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        _, table = addresses(ts)

        def view(i, r=r, table=table):
            u, a = r.keys[i], r.replies[i]
            return (
                table[u]["content"],
                table[u].get("time_anchor"),
                table[a]["content"] if a else None,
                table[a].get("time_anchor") if a else None,
            )

        pairs = [view(i) for i in range(len(r.keys))]
        sig = [{x} for x in pairs]
        parts = json.loads(
            (s / "mention-units-v1/projected" / (k + ".json")).read_text()
        )["rows"]
        raw = json.loads((out / "input" / (k + ".json")).read_text())["reports"]
        literal = [
            {
                x["text"][lo:hi].strip()
                for lo, hi, _ in parts[x["id"]]["parts"]
                if x["text"][lo:hi].strip()
            }
            for x in raw
        ]
        pages = []
        with np.load(out / "orders" / (k + ".npz")) as f:
            m = f["mention"]
            earlier = f["literal"]
            for j, order in enumerate(m):
                seed = order[:192].tolist()
                strict, reps = delay(seed, sig)
                old, deferred = delay(seed, literal)
                assert old == earlier[j, :192].tolist()
                counts.update(
                    n=1,
                    full_delayed=len(set(reps) & set(seed[:96])),
                    changed=int(set(strict[:96]) != set(seed[:96])),
                )
                pages.append({"mention": seed[:96], "whole": strict[:96]})
                for pos, i in enumerate(seed[:96]):
                    if i not in deferred:
                        continue
                    exact = [
                        pairs[idx] for idx in seed[:pos] if pairs[idx][0] == pairs[i][0]
                    ]
                    counts.update(
                        deferred=1,
                        same_user=int(bool(exact)),
                        different_reply=int(
                            bool(exact) and all(x[2] != pairs[i][2] for x in exact)
                        ),
                        same_reply=int(any(x[2] == pairs[i][2] for x in exact)),
                        same_time=int(
                            any(
                                (x[1], x[3]) == (pairs[i][1], pairs[i][3])
                                and x[1] is not None
                                for x in exact
                            )
                        ),
                        same_pair=int(pairs[i] in exact),
                        lost=int(i not in old[:96]),
                    )
        (folder / (k + ".json")).write_text(json.dumps(pages, separators=(",", ":")))
    assert counts["deferred"] == 650
    save(out / "deferral.csv", [dict(counts)])


def labels(s, out):
    reasons = defaultdict(Counter)
    missing = Counter()
    for k, ts, meta in chats(s, True):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        index, t = addresses(ts)
        file = k + ".json"
        traces = json.loads((out / "orders" / file).read_text())
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        with np.load(out / "orders" / (k + ".npz")) as f:
            m = f["mention"]
            old = f["literal"]
        for j, ((cat, q), trace) in enumerate(zip(tasks, traces, strict=True)):
            if cat == "abstention":
                flags = trace["flags"]["mention"]
                reasons[q["abstention_type"]].update(
                    n=1, **{name: int(value) for name, value in flags.items()}
                )
            ids = q.get("source_chat_ids")
            status, _ = sources(ids, index)
            if status == "ambiguous":
                for i in set(flatten(ids)):
                    if len(index[i]) <= 1:
                        continue
                    a, b = [t[x] for x in index[i]]
                    missing.update(
                        collisions=1,
                        same_index=int(a.get("index") == b.get("index")),
                        index_absent=int(
                            a.get("index") is None or b.get("index") is None
                        ),
                        different_anchor=int(
                            a.get("time_anchor") != b.get("time_anchor")
                        ),
                    )
            if status not in ("valid", "nonuser"):
                continue
            need = {index[x][0] for x in flatten(ids)}
            lost = set(m[j, :96]) - set(old[j, :96])
            for z in lost:
                u, a = r.keys[z], r.replies[z]
                if not need & {u, a}:
                    continue
                earlier = [
                    r.replies[v]
                    for v in m[j, :96]
                    if v != z and t[r.keys[v]]["content"] == t[u]["content"]
                ]
                missing.update(
                    displaced_cited=1,
                    user_needed=int(u in need),
                    reply_needed=int(a in need),
                    other_user_copy=int(bool(earlier)),
                    reply_copy=int(
                        bool(a)
                        and any(
                            v and t[v]["content"] == t[a]["content"] for v in earlier
                        )
                    ),
                )
    save(out / "observed.csv", [dict(missing)])
    save(out / "reasons.csv", [dict(group=k, **v) for k, v in reasons.items()])


if __name__ == "__main__":
    s, out = map(Path, sys.argv[1:])
    disclosure(s, out)
    grade(s, out, "whole", "whole.csv")
    labels(s, out)
