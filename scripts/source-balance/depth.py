"""Audit input rank depth separately from what fit in a reader packet."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from dual_pack import flatten, sources
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from recurrence import Index
from span_read import inputs

from broad import SYNTHESIS


def freeze(s, notes, out):
    verify(notes, out, "routes-seal.csv", "source-balance")
    path = out / "depth"
    path.mkdir()
    seals = []
    for scope, docs, questions, sims in inputs(s, notes):
        f = scope + ".json"
        ranks = load(out / "wide" / f)
        index = Index([(u, r) for _, _, u, r in docs.values()])
        keys = list(docs)
        orders = {}
        for j, q in enumerate(questions):
            name = f"{scope}-{j + 1}"
            if not SYNTHESIS.search(q["question"]):
                continue
            before, after, _, _ = index.search(q["question"], sims[j], len(keys))
            orders[name] = {
                "hybrid": [keys[i] for i in before],
                "feedback": [keys[i] for i in after],
            }
            assert orders[name]["feedback"][:100] == ranks[name]["hybrid"]
        assert orders.keys() == ranks.keys()
        dst = path / f
        dst.write_text(json.dumps(orders, separators=(",", ":")))
        seals.append({"file": "depth/" + f, "sha256": sha(dst)})
        print(scope, flush=True)
    save(out / "depth-seal.csv", seals)


def count(s, notes, out):
    verify(notes, out, "depth-seal.csv", "source-balance")
    sums = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        ranks = load(out / "depth" / (scope + ".json"))
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        for j, (cat, t) in enumerate(tasks, 1):
            if cat != "summarization":
                continue
            ids = t.get("source_chat_ids")
            status, _ = sources(ids, index)
            if status != "nonuser":
                continue
            targets = {
                "u" + str(int(index[z][0][1:]) - 1)
                for z in flatten(ids)
                if index[z][0].startswith("a")
            }
            for m, keys in ranks[f"{scope}-{j}"].items():
                for part in (scope.split("-")[0], "all"):
                    scores = sums[m, part]
                    scores.update(
                        n=1,
                        expected=len(targets),
                        addressable=len(targets.intersection(keys)),
                    )
                    for n in (16, 100, 200, 400, 1000):
                        hits = targets.intersection(keys[:n])
                        scores.update(
                            {
                                f"at{n}": len(hits),
                                f"complete{n}": int(hits == targets),
                                f"examined{n}": min(len(keys), n),
                            }
                        )
    assert sums["feedback", "all"]["at100"] == 817
    save(
        out / "depth.csv",
        [{"method": m, "split": p, **row} for (m, p), row in sorted(sums.items())],
    )


if __name__ == "__main__":
    {"freeze": freeze, "count": count}[sys.argv[1]](*map(Path, sys.argv[2:]))
