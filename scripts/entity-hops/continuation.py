"""Ask for additional rows through links without a walk-rank cutoff."""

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
from parent_rank import rr
from search_chain import permute

from extend import grade


def more(w, dense, edges):
    priority = rr(w)
    strength = {int(k): v[0] for k, v in edges.items()}
    by_link = sorted(strength, key=lambda j: (-strength[j], -priority[j]))
    agreement = priority + rr(dense)
    for i, j in enumerate(by_link):
        agreement[j] += 1 / (61 + i)
    paths = {
        "dense": dense,
        "walk_filter": [j for j in w if j in strength],
        "dense_filter": [j for j in dense if j in strength],
        "link": by_link,
        "three": w[np.argsort(-agreement[w], kind="stable")],
    }
    return {
        arm: permute([*w[:96], *seq], w)[:120].tolist() for arm, seq in paths.items()
    }


def rank(s, out):
    dest = out / "continued"
    dest.mkdir()
    for path in sorted((out / "orders").glob("*.json")):
        r = Reader(s / "chain-reader-v1/final/chains", path.stem)
        traces = json.loads(path.read_text())
        old = json.loads((out / "extended" / path.name).read_text())
        result = []
        for w, dense, t, v in zip(
            r.orders["walk"], r.orders["dense"], traces, old, strict=True
        ):
            pages = more(w, dense, t["mention"])
            assert all(seq[:96] == w[:96].tolist() for seq in pages.values())
            result.append({"mention": v["mention"], "next24": v["next24"], **pages})
        (dest / path.name).write_text(json.dumps(result, separators=(",", ":")))


def audit(s, out):
    counts = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        traces = json.loads((out / "orders" / (k + ".json")).read_text())
        for (cat, q), t, w in zip(tasks, traces, r.orders["walk"], strict=True):
            ids = q.get("source_chat_ids")
            if sources(ids, index)[0] not in ("valid", "nonuser"):
                continue
            need = {back[index[x][0]] for x in flatten(ids)}
            missing = need - set(w[:96])
            if not missing:
                continue
            priority = rr(w)
            linked = {int(j): v[0] for j, v in t["mention"].items()}
            eligible = {
                j for j, v in linked.items() if priority[j] * (1 + v) >= priority[w[95]]
            }
            for name in ("all", cat):
                counts[name].update(
                    questions=1,
                    missing=len(missing),
                    linked=len(missing & linked.keys()),
                    could_enter=len(missing & eligible),
                    all_linked=int(missing <= linked.keys()),
                    all_could_enter=int(missing <= eligible),
                )
    save(out / "ceiling.csv", [dict(category=k, **v) for k, v in counts.items()])


if __name__ == "__main__":
    s, out = map(Path, sys.argv[1:])
    rank(s, out)
    grade(s, out, "continued", "continuation.csv")
    audit(s, out)
