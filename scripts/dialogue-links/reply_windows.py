"""Secondary source reachability only. Freeze neighborhoods before loading citation keys."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dual_pack import flatten, sources
from identity_slots_dates import verify
from intact_score import paired
from measure import save, sha
from reader import load

from dialogue_pack import chats
from reply_search import adjacent


def expand(keys, position, anchors, offsets):
    order = {}
    for k in anchors:
        for a in offsets:
            i = position[k] + a
            if 0 <= i < len(keys):
                order.setdefault(keys[i], None)
            if len(order) == len(anchors):
                return list(order)
    assert not anchors
    return []


def prepare(s, notes, out):
    verify(notes, out, "seal.csv", "dialogue-links")
    verify(notes, out, "rank-seal.csv", "dialogue-links")
    rows = {}
    for scope, turns, _ in chats(s):
        keys = ["u" + str(i) for i, _ in sorted(adjacent(turns, len(turns)))]
        positions = {k: i for i, k in enumerate(keys)}
        plan = load(out / "pack" / (scope + ".json"))
        for n, meta in enumerate(load(out / "rank" / (scope + ".json")), 1):
            name = scope + "-" + str(n)
            base = meta["Joint"]
            stride = [keys[i * len(keys) // len(base)] for i in range(len(base))]
            options = {
                "guided": base,
                "neighbors": expand(keys, positions, base, [0, -1, 1]),
                "prior": expand(keys, positions, base, [0, -1]),
                "following": expand(keys, positions, base, [0, 1]),
                "stride": stride,
            }
            assert all(len(v) == len(set(v)) == len(base) for v in options.values())
            rows[name] = [plan[name]["width"], options]
    assert len(rows) == 2000
    p = out / "windows.json"
    p.write_text(json.dumps(rows, separators=(",", ":")))
    save(out / "window-seal.csv", [{"file": p.name, "sha256": sha(p)}])


def grade(s, notes, out):
    verify(notes, out, "window-seal.csv", "dialogue-links")
    rows = load(out / "windows.json")
    values = defaultdict(dict)
    totals = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        for i, (cat, t) in enumerate(tasks, 1):
            name = scope + "-" + str(i)
            width, options = rows.pop(name)
            raw = t.get("source_chat_ids")
            if sources(raw, index)[0] != "nonuser":
                continue
            wanted = {
                "u" + str(int(k[1:]) - 1)
                for k in {index[z][0] for z in flatten(raw)}
                if k.startswith("a")
            }
            for policy, ranking in options.items():
                for label, n in (
                    ("pool", len(ranking)),
                    ("first16", 16),
                    ("slotCount", width),
                ):
                    count = len(wanted.intersection(ranking[:n]))
                    for group in (
                        "all",
                        "summaries" if cat == "summarization" else "others",
                    ):
                        key = group, label, policy
                        totals[key].update(
                            n=1,
                            targets=len(wanted),
                            found=count,
                            any=int(count > 0),
                            complete=int(count == len(wanted)),
                            slots=len(ranking[:n]),
                        )
                        values[key][name] = count / len(wanted)
    assert not rows
    result = []
    for (g, l, p), v in sorted(totals.items()):
        old = values[g, l, "guided"]
        scores = values[g, l, p]
        diffs = paired({k: (old[k], scores[k]) for k in scores})
        result.append(dict(group=g, stage=l, method=p, **v, **diffs))
    save(out / "windows.csv", result)


if __name__ == "__main__":
    {"prepare": prepare, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
