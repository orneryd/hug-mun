"""Read question text, action offsets and frozen routes only. Keep score inputs out."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from preference import LIMIT
from protect import votes
from read_review import snapshot
from replay_beam import CONTROLS
from selection import verified
from target import ARMS, actions, bind, compare, substantive

PRIOR = ("peak", "tight", "cover", "bound", "pinned")
BASE = CONTROLS + PRIOR


def run(s, x, z, u, previous, out):
    root = out / "depth"
    root.mkdir()
    requests = json.loads((out / "questions.json").read_text())
    stats = Counter()
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        file = scope + ".json"
        path = scope + ".npz"
        assert spans == json.loads((s / "action-rows-v1/parsed" / file).read_text())
        walks = json.loads((x / "walks" / file).read_text())
        pairs = dict(verified(x, file, walks))
        assert pairs == {v: k for k, v in parents.items()}
        questions = requests[scope]
        assert [q[0] for q in questions] == [
            r["text"] for r in json.loads((x / "queries" / file).read_text())["reads"]
        ]
        routes = json.loads((z / "routes" / file).read_text())
        with np.load(previous / "depth" / path) as old:
            data = {k: old[k] for a in BASE for k in (a, a + "cost")}
            for k in ("ids", "eligiblemask", *(a + "held" for a in PRIOR)):
                data[k] = old[k]
        assert data["ids"].tolist() == list(docs)
        with np.load(u / "depth" / path) as old:
            bonus = old["bonus"]
        with np.load(s / "distinct-evidence-v1/replay/orders" / path) as f:
            orders = f["mention"]
        for arm in ARMS:
            data[arm] = data["conditional"].copy()
            data[arm + "cost"] = data["conditionalcost"].copy()
            data[arm + "held"] = np.zeros_like(data["conditional"], bool)
        by_verb = defaultdict(list)
        for k, rows in spans.items():
            for a in actions(k, docs[k]["content"], rows):
                by_verb[a.verb].append(a)
        audit = []
        for i, ((text, parse), walk, route, order) in enumerate(
            zip(questions, walks["reads"], routes, orders, strict=True)
        ):
            ctl = data["conditional"][i]
            visible = {k for k, j in pos.items() if ctl[j] <= 4}
            page = {k for k, j in pos.items() if ctl[j] == 5}
            shown = visible | page
            movable = {k for k in page if k in parents and parents[k] not in groups}
            linked = set(route["Linked"])
            hits = set(route["Guided"])
            assert route["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            assert hits == linked & set(walk["pool"])
            eligible = linked - shown
            assert {pos[k] for k in eligible} == set(
                np.flatnonzero(data["eligiblemask"][i])
            )
            addr, family, status = bind(text, parse, by_verb, visible)
            stats.update(
                questions=1,
                starts=len(visible),
                eligible=len(eligible),
                no_link=int(not eligible),
                no_guided=int(not hits),
                no_movable=int(not movable),
            )
            stats[status] += 1
            candidate = potential = None
            fresh = 0
            if addr:
                parent = addr[0]
                potential = pairs.get(parent)
                if potential is None:
                    stats["unlinked"] += 1
                elif potential in shown:
                    stats["already"] += 1
                elif not substantive(
                    docs[potential]["content"], docs[parent]["content"]
                ):
                    stats["copy_or_question"] += 1
                else:
                    candidate = potential
            if candidate:
                assert candidate in eligible
                related = {pairs[k] for k in family if k in pairs}
                ranks = votes([reader.keys[j] for j in order])
                pool = votes(walk["pool"])
                boost = votes([k for k in walk["pool"] if k in hits])
                base = {
                    k: ranks[parents[k]]
                    + pool.get(k, 0)
                    + 10000000 * int(bonus[i, pos[k]])
                    for k in movable
                }
                guided = {k: v + boost.get(k, 0) for k, v in base.items()}
                free = LIMIT - int(data["conditionalcost"][i, 4])
                moves, counts = compare(
                    text,
                    docs,
                    shown,
                    movable,
                    related,
                    candidate,
                    hits,
                    fees,
                    free,
                    8000,
                    guided,
                    base,
                )
                stats.update(counts)
                fresh = counts["fresh"]
                for arm, move in moves.items():
                    if not move:
                        continue
                    added, *drop = move
                    data[arm][i, [pos[k] for k in drop]] = 255
                    data[arm][i, pos[added]] = 5
                    data[arm + "held"][i, pos[added]] = True
                    cost = LIMIT - free + fees[added] - sum(fees[k] for k in drop)
                    assert 0 < cost <= LIMIT
                    data[arm + "cost"][i, 4] = cost
            audit.append([pos.get(potential, -1), pos.get(candidate, -1), fresh])
        data["nominations"] = np.asarray(audit, dtype=np.int32)
        np.savez_compressed(root / path, **data)
    assert stats["questions"] == 2000
    save(out / "routing.csv", [dict(stats)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
