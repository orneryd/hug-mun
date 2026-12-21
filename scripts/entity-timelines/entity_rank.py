"""Rank one checked timeline first. This stage has no access to grading inputs."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from continue_paths import parents_first
from dialogue_pack import chats
from measure import save
from preference import preference, stream
from read_review import snapshot
from reply_paths import baseline, ranked

CONTROLS = ("reports", "ordinary", "conditional", "guided_cursor", "episode")
ARMS = ("entity", "seed_only", "no_question")


def nominate(index, streams, seeds, text):
    votes = Counter(j for k in set(seeds) for j in index.get(k, ()))
    order = sorted(votes, key=lambda j: (-votes[j], len(streams[j]["ids"]), j))
    for j in order:
        item = streams[j]
        if text is None or re.search(
            r"(?<!\w)" + re.escape(item["form"]) + r"(?!\w)", text
        ):
            return item["ids"]
    return []


def run(s, w, out):
    dest = out / "depth"
    dest.mkdir()
    totals = defaultdict(Counter)
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        streams = json.loads((out / "streams" / name).read_text())
        index = defaultdict(list)
        for j, item in enumerate(streams):
            assert len({r.episode[k] for k in item["ids"]}) > 1
            for k in item["ids"]:
                index[k].append(j)
        queries = json.loads((out / "queries" / name).read_text())["reads"]
        walks = json.loads((out / "walks" / name).read_text())
        pairs = dict(walks["pairs"])
        assert pairs == {v: k for k, v in parents.items()}
        pos = {k: j for j, k in enumerate(docs)}
        fn = scope + ".npz"
        with np.load(w / "depth" / fn) as z:
            assert z["ids"].tolist() == list(docs)
            data = {k: z[k] for a in CONTROLS for k in (a, a + "cost")}
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as z:
            seqs = z["mention"]
        for a in ARMS:
            data[a] = data["reports"].copy()
            data[a + "cost"] = data["reportscost"].copy()
            data[a + "mask"] = np.zeros_like(data[a], dtype=bool)
        for i, (q, walk, seq) in enumerate(
            zip(queries, walks["reads"], seqs, strict=True)
        ):
            d = data["reports"][i]
            shown = {k for k, j in pos.items() if d[j] <= 4}
            zero = {k for k, j in pos.items() if d[j] == 0}
            ids = [r.keys[j] for j in seq]
            plain = ranked(baseline(ids, pairs, fees, zero), set())
            front = parents_first(ids, pairs, shown, fees, walk, preference(q["text"]))[
                "conditional"
            ]
            tail = list(dict.fromkeys(k for k in front + plain if k not in shown))
            assert q["base"] == [k for k in ids if k in zero][:24]
            seeds = set(q["base"])
            guided = seeds.union(parents[k] for k in walk["guided"])
            text = " ".join(q["text"].casefold().split())
            seed = nominate(index, streams, seeds, text)
            anchor = nominate(index, streams, guided, text)
            broad = nominate(index, streams, guided, None)
            for a, block in (
                ("conditional", []),
                ("entity", anchor),
                ("seed_only", seed),
                ("no_question", broad),
            ):
                unread = set(block) - shown
                queue = [k for k in block if k in unread] + [
                    k for k in tail if k not in unread
                ]
                pages, spent = stream(queue, fees, groups, parents, shown, 1)
                attempt = d.copy()
                if pages:
                    attempt[[pos[k] for k in pages[0]]] = 5
                cost = (spent or [0])[0]
                ctl = data["conditional"][i]
                if not unread:
                    assert (
                        np.array_equal(attempt, ctl)
                        and cost == data["conditionalcost"][i, 4]
                    )
                if a == "conditional":
                    continue
                data[a][i] = attempt
                data[a + "cost"][i, 4] = cost
                data[a + "mask"][i, [pos[k] for k in block]] = True
                totals[a].update(
                    questions=1,
                    bound=int(bool(block)),
                    pending=int(bool(unread)),
                    differing_from_seed=int(block != seed),
                    changed=int(not np.array_equal(attempt, ctl)),
                    added=int(np.sum(attempt < ctl)),
                    displaced=int(np.sum(attempt > ctl)),
                    all_delivered=int(
                        bool(block) and all(attempt[pos[k]] <= 5 for k in block)
                    ),
                )
        np.savez_compressed(dest / fn, ids=list(docs), **data)
    save(out / "activity.csv", [dict(arm=a, **v) for a, v in totals.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
