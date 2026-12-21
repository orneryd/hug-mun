"""Oracle diagnostics only. A nearby cited item is invisible to a live reader."""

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
from page import Reader


def inspect(s, native, out):
    rows = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        ids, _ = addresses(ts)
        r = Reader(s / "chain-reader-v1/final/chains", k)
        idx = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        links = defaultdict(list)
        for path in json.loads((native / "returned" / (k + ".json")).read_text())[
            "paths"
        ]:
            group = frozenset(idx[x] for x in path)
            for j in group:
                links[j].append(group)
        episodes = [r.episode[x] for x in r.keys]
        questions = [(c, q) for c, qs in ast.literal_eval(meta).items() for q in qs]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as data:
            seq = data["mention"]
        for (cat, q), order in zip(questions, seq, strict=True):
            listed = q.get("source_chat_ids")
            status, _ = sources(listed, ids)
            if status not in ("valid", "nonuser"):
                continue
            need = {idx[ids[x][0]] for x in flatten(listed)}
            first = set(order[:96])
            page = set(order[:120])
            miss = need - page
            c = Counter(
                n=1,
                need=len(need),
                miss=len(miss),
                none=int(not first & need),
                failed=int(bool(miss)),
                impossible=int(len(need) > 120),
                entire=int(len(page) == len(r.keys)),
                one_left=int(len(miss) == 1),
                all_missed=int(need == miss),
            )
            for mode, seed in (("any", first), ("cited", first & need)):
                ep = {episodes[i] for i in seed}
                covered = 0
                for i in miss:
                    neighbor = i - 1 in seed or i + 1 in seed
                    segment = episodes[i] in ep
                    mention = any(
                        not path.isdisjoint(seed) for path in links.get(i, ())
                    )
                    reached = neighbor or segment or mention
                    covered += int(reached)
                    for label, v in (
                        ("next", neighbor),
                        ("episode", segment),
                        ("mention", mention),
                        ("reachable", reached),
                    ):
                        c[mode + "_" + label] += int(v)
                c[mode + "_all"] = int(bool(miss) and covered == len(miss))
            for key in (
                ("all", "all"),
                ("all", cat),
                (k.split("-")[0], cat),
                (
                    "all",
                    "broad" if cat in ("event_ordering", "summarization") else "rest",
                ),
            ):
                rows[key].update(c)
    assert rows["all", "all"]["failed"] == 474
    keys = list(rows["all", "all"])
    save(
        out / "gaps.csv",
        [
            dict(length=l, task=t, **{k: c[k] for k in keys})
            for (l, t), c in rows.items()
        ],
    )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
