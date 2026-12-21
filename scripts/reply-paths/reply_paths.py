"""Reorder actual source addresses only. Never promote a candidate to a fact."""

import bisect
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from preference import stream
from read_review import snapshot
from review import required

ARMS = ("reports", "direct", "window", "guided", "pool", "combined", "protected")
PAGES = 4


def votes(walk):
    direct = set(walk["direct"])
    near = set(walk["window"])
    matched = set(walk["guided"])
    pool = set(walk["pool"])
    assert matched <= near & pool
    return {
        "reports": set(),
        "direct": direct,
        "window": direct | near,
        "guided": direct | matched,
        "pool": pool,
        "combined": direct | matched | pool,
    }


def baseline(ids, replies, fees, seen):
    # Keep the frozen exchange rank, including stable report-before-reply ties.
    score = {}
    i = 0
    for k in ids:
        unread = [x for x in (k, replies.get(k)) if x and x not in seen]
        if unread:
            for x in unread:
                score[x] = (1 / (25 + i) / fees[x]) * (4 if x == k else 1)
            i += 1
    return score


def ranked(score, boost):
    return sorted(score, key=lambda k: -score[k] * (4 if k in boost else 1))


def protected(pages, spent, order, parents, fees, groups, base):
    # A slot is reusable once, only for a reply with no disputed parent.
    def eligible(k):
        return k in parents and parents[k] not in groups

    scheduled = {k for page in pages for k in page}
    available = [
        k for k in order if eligible(k) and k not in base and k not in scheduled
    ]
    priority = {k: i for i, k in enumerate(order)}
    result = [list(page) for page in pages]
    costs = list(spent)
    for i, page in enumerate(result):
        if i and not pages[i - 1]:
            continue  # Never alter an item buffered across page boundaries.
        for j, k in enumerate(page):
            if not eligible(k):
                continue
            for index, x in enumerate(available):
                if priority[x] >= priority[k]:
                    break
                if fees[x] <= fees[k]:
                    page[j] = available.pop(index)
                    costs[i] -= fees[k] - fees[x]
                    # Keep a displaced reply available for a lower ranked slot.
                    bisect.insort(available, k, key=priority.get)
                    break
    return result, costs


def run(s, prior, out):
    dest = out / "depth"
    dest.mkdir()
    stats = defaultdict(Counter)
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        native = json.loads((out / "walks" / (scope + ".json")).read_text())
        pairs = dict(native["pairs"])
        assert pairs == {v: k for k, v in parents.items()} and len(pairs) == len(
            native["pairs"]
        )
        pos = {k: i for i, k in enumerate(docs)}
        filename = scope + ".npz"
        with np.load(prior / "depth" / filename) as old:
            assert old["ids"].tolist() == list(docs)
            saved = old["128000reports"]
            charges = old["128000reportscost"][:, :PAGES]
        with np.load(s / "distinct-evidence-v1/replay/orders" / filename) as z:
            order = z["mention"]
        arrays = {a: np.full(saved.shape, 255, dtype=np.uint8) for a in ARMS}
        costs = {a + "cost": np.zeros_like(charges) for a in ARMS}
        for i, (seq, walk, start) in enumerate(
            zip(order, native["reads"], saved, strict=True)
        ):
            ids = [r.keys[j] for j in seq]
            seen = {k for k, j in pos.items() if start[j] == 0}
            expected = [
                pairs[k] for k in [u for u in ids if u in seen][:24] if k in pairs
            ]
            assert walk["direct"] == expected and walk["starts"] == expected[:2]
            assert all(set(xs) <= parents.keys() for xs in walk.values())
            base = baseline(ids, pairs, fees, seen)
            assert len(base) + len(seen) == len(pos)
            sets = votes(walk)
            first, paid = stream(
                ranked(base, sets["reports"]), fees, groups, parents, seen, PAGES
            )
            for arm in ARMS:
                weight = sets["combined" if arm == "protected" else arm]
                if arm == "reports":
                    pages, spent = first, paid
                elif arm == "protected":
                    pages, spent = protected(
                        first, paid, ranked(base, weight), parents, fees, groups, seen
                    )
                else:
                    ordering = ranked(base, weight)
                    pages, spent = stream(ordering, fees, groups, parents, seen, PAGES)
                result = arrays[arm][i]
                result[start == 0] = 0
                shown = set(seen)
                for j, page in enumerate(pages, 1):
                    assert not shown.intersection(page) and len(set(page)) == len(page)
                    shown.update(page)
                    assert all(set(g) <= shown for g in required(page, parents, groups))
                    result[[pos[k] for k in page]] = j
                costs[arm + "cost"][i, : len(spent)] = spent
                if arm == "reports":
                    assert np.array_equal(result, np.where(start <= PAGES, start, 255))
                    assert np.array_equal(costs["reportscost"][i], charges[i])
                if arm == "protected":
                    assert all(
                        result[pos[k]] == arrays["reports"][i, pos[k]] for k in r.keys
                    )
                stats[arm].update(
                    requests=1,
                    empty_vote=int(not weight),
                    no_unread_vote=int(not weight - seen),
                    changed=int(
                        not np.array_equal(
                            result <= PAGES, arrays["reports"][i] <= PAGES
                        )
                    ),
                    eligible=len(weight - seen),
                    new_guided=len(set(walk["guided"]) - seen - set(walk["direct"])),
                    no_new_guided=int(
                        not (set(walk["guided"]) - seen - set(walk["direct"]))
                    ),
                    empty_guided=int(not walk["guided"]),
                    no_start=int(not expected),
                )
        np.savez_compressed(dest / filename, ids=list(docs), **arrays, **costs)
    save(out / "activity.csv", [dict(arm=a, **x) for a, x in stats.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
