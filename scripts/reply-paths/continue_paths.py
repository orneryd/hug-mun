"""Use only remaining payload or a separately charged page. Preserve every old row."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from preference import LIMIT, stream
from read_review import snapshot

from reply_paths import PAGES, baseline, ranked

POLICIES = (
    "reports",
    "slack",
    "cursor",
    "ordinary",
    "guided",
    "pool",
    "combined",
    "both",
    "parent",
    "priced",
    "fused",
    "conditional",
)


def parents_first(ids, pairs, shown, fees, walk, cue):
    # The pair inventory was read back from actual HAS_RESPONSE endpoints.
    available = [
        pairs[k] for k in ids if k in shown and k in pairs and pairs[k] not in shown
    ]
    prior = {k: 1 / (25 + i) for i, k in enumerate(available)}
    fused = prior.copy()
    for order in (walk["pool"], walk["guided"]):
        for i, k in enumerate(order):
            if k in fused:
                fused[k] += 1 / (25 + i)
    combined = sorted(available, key=lambda k: -fused[k] / fees[k])
    return {
        "parent": available,
        "priced": sorted(available, key=lambda k: -prior[k] / fees[k]),
        "fused": combined,
        "conditional": combined if cue == "assistant" else [],
    }


def insert(order, depth, costs, fees, parents, groups, loc):
    # Plan the four response pages together. Fill existing gaps only with
    # complete records whose appearance cannot alter dispute status.
    depth = depth.copy()
    costs = costs.copy()
    spare = [LIMIT - int(n) if n else 0 for n in costs]
    for k in order:
        p = parents[k]
        if p in groups or depth[loc[k]] != 255:
            continue
        for j, left in enumerate(spare):
            if fees[k] <= left:
                depth[loc[k]] = j + 1
                costs[j] += fees[k]
                spare[j] -= fees[k]
                break
    return depth, costs


def run(s, control, prior, out):
    (out / "depth").mkdir(parents=True)
    totals = Counter()
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        filename = scope + ".npz"
        native = json.loads((prior / "walks" / (scope + ".json")).read_text())
        pairs = dict(native["pairs"])
        with np.load(control / "depth" / filename) as z:
            cues = z["cues"]
            full = z["128000reports"]
            fifth = z["128000reportscost"][:, PAGES]
        with np.load(prior / "depth" / filename) as z:
            fixed = z["reports"]
            costs = z["reportscost"]
            assert z["ids"].tolist() == list(docs)
        with np.load(s / "distinct-evidence-v1/replay/orders" / filename) as z:
            seqs = z["mention"]
        results = {a: np.empty_like(fixed) for a in POLICIES}
        bills = {
            a + "cost": np.zeros((len(fixed), PAGES + 1), dtype=np.uint16)
            for a in POLICIES
        }
        for i, (seq, w, old, paid) in enumerate(
            zip(seqs, native["reads"], fixed, costs, strict=True)
        ):
            assert np.array_equal(old, np.where(full[i] <= PAGES, full[i], 255))
            visible = {k for k, j in pos.items() if old[j] <= PAGES}
            priority = list(dict.fromkeys(w["direct"] + w["guided"] + w["pool"]))
            candidates = sorted(priority, key=lambda k: parents[k] not in visible)
            padded, used = insert(candidates, old, paid, fees, parents, groups, pos)
            totals.update(
                requests=1,
                filled=int(np.sum(old != padded)),
                changed=int(not np.array_equal(old, padded)),
                unused=int(LIMIT * PAGES - paid.sum()),
                extra=int(used.sum() - paid.sum()),
            )
            ids = [r.keys[j] for j in seq]
            order = ranked(
                baseline(ids, pairs, fees, {k for k, j in pos.items() if old[j] == 0}),
                set(),
            )
            extended = parents_first(ids, pairs, visible, fees, w, cues[i])
            for arm in POLICIES:
                pad = arm in ("slack", "both")
                d = results[arm][i]
                d[:] = padded if pad else old
                bill = bills[arm + "cost"][i]
                bill[:PAGES] = used if pad else paid
                if arm in ("reports", "slack"):
                    continue
                if arm == "cursor":
                    d[full[i] == PAGES + 1] = PAGES + 1
                    bill[PAGES] = fifth[i]
                else:
                    prefix = {
                        **extended,
                        "ordinary": [],
                        "guided": list(dict.fromkeys(w["direct"] + w["guided"])),
                        "pool": w["pool"],
                        "combined": candidates,
                        "both": candidates,
                    }[arm]
                    shown = (
                        visible
                        if not pad
                        else {k for k, j in pos.items() if d[j] <= PAGES}
                    )
                    queue = list(
                        dict.fromkeys(k for k in prefix + order if k not in shown)
                    )
                    pages, spent = stream(queue, fees, groups, parents, shown, 1)
                    if pages:
                        d[[pos[k] for k in pages[0]]] = PAGES + 1
                        bill[PAGES] = spent[0]
                assert np.array_equal(d[old <= PAGES], old[old <= PAGES])
        np.savez_compressed(
            out / "depth" / filename, ids=list(docs), **results, **bills
        )
    save(out / "activity.csv", [dict(totals)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
