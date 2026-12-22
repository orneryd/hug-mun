"""Post-seal audit of the route and price of omitted citations. Never used for selection."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from facets import ARMS, features
from inventory import addresses
from measure import save
from read_review import snapshot
from second_read import load


def audit(s, prior, out):
    questions = load(prior / "questions.json")
    parsed = load(out.parent / "clues.json")
    stats = defaultdict(Counter)
    routes = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, _ = addresses(ts)
        _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as f:
            d = dict(f)
        for i, q in enumerate(
            q for section in ast.literal_eval(meta).values() for q in section
        ):
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            want = {ix[j][0] for j in flatten(raw)}
            depth = d["tight"][i]
            gap = {k for k in want if depth[pos[k]] > 5}
            text = questions[scope][i][0]
            typed, _ = features(text, parsed[text])
            multi = len(set(typed.values())) >= 2
            for k in gap:
                j = pos[k]
                parent = parents.get(k)
                allowed = not parent or (
                    depth[pos[parent]] <= 4 and d["eligiblemask"][i, j]
                )
                need = {k} | set(groups.get(parent or k, ()))
                cheap = bool(
                    allowed and sum(fees[b] for b in need if depth[pos[b]] > 4) <= 2000
                )
                for a in ARMS:
                    offered = bool(d[a + "offers"][i, j])
                    selected = bool(d[a + "held"][i, j])
                    assert not offered or allowed
                    assert not selected or (cheap and offered)
                    stats[a].update(
                        missing=1,
                        affordable=int(cheap),
                        offered=int(offered),
                        affordable_offered=int(cheap and offered),
                        selected=int(selected),
                        single=int(len(gap) == 1),
                        single_affordable=int(len(gap) == 1 and cheap),
                        single_affordable_multi=int(len(gap) == 1 and cheap and multi),
                        single_affordable_offered=int(
                            len(gap) == 1 and cheap and offered
                        ),
                        single_selected=int(len(gap) == 1 and selected),
                    )
                if d["intersectoffers"][i, j]:
                    route = (
                        "local"
                        if d["localoffers"][i, j]
                        else ("pair" if d["exchange_onlyoffers"][i, j] else "timeline")
                    )
                    routes[route].update(
                        offered=1,
                        user=int(not parent),
                        affordable=int(cheap),
                        single=int(len(gap) == 1),
                        selected=int(d["intersectheld"][i, j]),
                    )
    assert (
        stats["intersect"]["missing"] == 2249
        and stats["intersect"]["single_affordable"] == 29
    )
    save(out / "opportunities.csv", [dict(arm=a, **v) for a, v in stats.items()])
    save(out / "routes.csv", [dict(route=k, **v) for k, v in sorted(routes.items())])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
