"""Post-ranking opportunity counts only. Uses source keys never sent to queries."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from page import Reader

from requests_follow import forms


def run(s, graph, out):
    groups = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        file = k + ".json"
        raw = json.loads((graph / "input" / file).read_text())
        plans = json.loads((graph / "queries" / file).read_text())
        native = json.loads((graph / "projected" / file).read_text())["more"]
        starts = json.loads((graph / "restart" / file).read_text())["more"]
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        postings = defaultdict(set)
        for i, src in enumerate(raw["reports"]):
            for term in forms(src["text"]):
                postings[term].add(i)
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for cap in (96, 120):
            with np.load(out / str(cap) / "orders" / (k + ".npz")) as f:
                walk = f["walk"]
            for qi, (cat, q) in enumerate(tasks):
                ids = q.get("source_chat_ids")
                state, _ = sources(ids, index)
                if state not in ("valid", "nonuser"):
                    continue
                need = {back[index[x][0]] for x in flatten(ids)}
                base = set(walk[qi, :cap])
                seed = set(walk[qi, : cap - 24])
                missing = need - base
                h = 2 * qi + int(cap == 120)
                plan = plans[h]
                active = plan["focus"] is not None
                selected = set()
                matching = set()
                displaced = False
                if active:
                    for pos, (parts, num, _) in enumerate(plan["checks"]):
                        hit = set.intersection(*(postings[w] for _, _, w in parts))
                        assert len(hit & seed) == num
                        if not num:
                            matching.update(hit)
                        if pos == plan["focus"]:
                            selected = hit
                            displaced = any(not postings[w] for _, _, w in parts)
                candidates = set()
                if active:
                    for name in ("whole", "part"):
                        for field in ("guided", "wide"):
                            candidates.update(back[x] for x in native[h][name][field])
                    for j in (2 * h, 2 * h + 1):
                        if "new" in starts[j]:
                            candidates.update(
                                back[x] for x in starts[j]["new"]["guided"]
                            )
                for name in ["all", "failed" if missing else "complete", cat]:
                    groups[cap, name].update(
                        n=1,
                        requests=int(active),
                        missing=int(bool(missing)),
                        absent_term=int(displaced),
                        no_same_source=int(active and not selected),
                        any_check_on_miss=int(bool(missing & matching)),
                        selected_on_miss=int(bool(missing & selected)),
                        any_path=int(bool(missing & candidates)),
                        all_on_path=int(bool(missing) and missing <= candidates),
                        oracle_gain=int(
                            bool(missing)
                            and missing <= candidates
                            and len(missing) <= 8
                            and len(need - seed) <= 24
                        ),
                    )
    save(
        out / "opportunity.csv",
        [dict(cap=c, group=k, **v) for (c, k), v in groups.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
