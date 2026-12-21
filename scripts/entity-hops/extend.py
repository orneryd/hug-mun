"""Exploratory ablations and cost-matched additional reads."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from page import Reader
from search_chain import permute

from rank_hops import associations, choose, postings


def variants(w, m, lookups):
    keep = w[:96]
    append = permute(keep, m)
    size = len(set(keep) | set(m[:96]))
    assert set(append[:size]) == set(keep) | set(m[:96])
    pages = {
        "walk": w[:96],
        "mention": m[:96],
        "append": append[:size],
        "next24": append[:120],
    }
    for role, l in lookups.items():
        all_keys, _ = associations(w, l)
        pages[role] = choose(w, {i: t[0] for i, t in all_keys.items()})[:96]
    return pages


def rank(s, graph, out):
    d = out / "extended"
    d.mkdir()
    for path in sorted((graph / "groups").glob("*.json")):
        k = path.stem
        r = Reader(s / "chain-reader-v1/final/chains", k)
        index = {u: i for i, u in enumerate(r.keys)}
        groups = json.loads(path.read_text())
        paths = json.loads((graph / "returned" / path.name).read_text())["paths"]
        split = defaultdict(list)
        for group, p in zip(groups, paths, strict=True):
            label = group["role"]
            split[label if label in ("actor", "object") else "name"].append((group, p))
        lookups = {}
        for key in ("name", "actor", "object"):
            pairs = split[key]
            lookups[key] = postings([x[0] for x in pairs], [x[1] for x in pairs], index)
        with np.load(out / "orders" / (k + ".npz")) as f:
            rows = [
                {a: seq.tolist() for a, seq in variants(w, m, lookups).items()}
                for w, m in zip(f["walk"], f["mention"], strict=True)
            ]
        (d / path.name).write_text(json.dumps(rows, separators=(",", ":")))


def grade(s, out, directory="extended", output="extension.csv"):
    counts = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for k, ts, meta in chats(s, True):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for x in pair
            if x
        }
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        rows = json.loads((out / directory / (k + ".json")).read_text())
        tasks = [q for qs in ast.literal_eval(meta).values() for q in qs]
        for i, (q, row) in enumerate(zip(tasks, rows, strict=True)):
            ids = q.get("source_chat_ids")
            if sources(ids, index)[0] not in ("valid", "nonuser"):
                continue
            need = [back[index[x][0]] for x in set(flatten(ids))]
            for a, page in row.items():
                shown = set(page)
                n = len(shown)
                assert n == len(page)
                base = set(r.orders["walk"][i, :n])
                hit = sum(j in shown for j in need)
                prior = sum(j in base for j in need)
                ok = int(hit == len(need))
                target = int(prior == len(need))
                diff = ok - target

                def cost(p, replies=r.replies):
                    return sum(1 + bool(replies[j]) for j in p)

                counts[a].update(
                    n=1,
                    complete=ok,
                    control=target,
                    wins=int(diff > 0),
                    losses=int(diff < 0),
                    addresses=hit,
                    prior=prior,
                    exchanges=n,
                    returned=cost(shown),
                    control_returned=cost(base),
                    full=int(n == len(r.keys)),
                )
                paired[a][k][0] += diff
                paired[a][k][1] += 1
    stats = []
    for a, c in counts.items():
        lo, hi = interval(paired[a])
        stats.append(dict(arm=a, **c, low=lo, high=hi))
        assert c["n"] == 1733
    assert counts["mention"]["complete"] == 1211
    save(out / output, stats)


if __name__ == "__main__":
    s, g, out = map(Path, sys.argv[1:])
    rank(s, g, out)
    grade(s, out)
