"""Frozen first read plus one targeted linked reply. No labels or rubrics."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import report_pairs
from dialogue_pack import chats
from examples import NOTES
from fiction import police
from follow_role import Fiction, gather, priorities
from index_events import Index
from measure import save
from owner_rank import correction
from preference import LIMIT
from protect import votes
from read_review import snapshot
from reports import table
from scope_binding import extract
from selection import verified

ARMS = ("targeted", "rank_only", "question_only", "local_only", "swap")
BASE = (
    "reports",
    "ordinary",
    "conditional",
    "tight",
    "neutral_pair",
    "fused",
    "same_ref",
)


def purchase(queue, room, fees, replace=()):
    for k in queue:
        if fees[k] <= min(room, 2000):
            return k, None
    for k in queue:
        if fees[k] <= 2000:
            for old in replace:
                if fees[k] <= room + fees[old]:
                    return k, old
    return None, None


def load(p):
    return json.loads(p.read_text())


def run(s, t, w, x, z, prior, src, out):
    dest = out / "depth"
    dest.mkdir()
    questions = load(prior / "questions.json")
    stats = Counter()
    outcomes = defaultdict(Counter)
    trace = []
    for scope, ts, _ in chats(s, False):
        reader, docs, parents, spans, groups, fees = snapshot(s, scope, ts)
        pos = {k: i for i, k in enumerate(docs)}
        name = scope + ".json"
        file = scope + ".npz"
        walks = load(x / "walks" / name)
        pairs = dict(verified(x, name, walks))
        assert pairs == {v: k for k, v in parents.items()}
        routes = load(z / "routes" / name)
        qs = questions[scope]
        assert [q for q, _ in qs] == [
            r["text"] for r in load(x / "queries" / name)["reads"]
        ]
        index = Index(docs, {**spans, **load(src / "frames" / name)})
        with np.load(src / "trial/depth" / file) as d:
            data = {k: d[k] for a in BASE for k in (a, a + "cost")}
            data.update(
                {
                    k: d[k]
                    for k in ("ids", "eligiblemask", "tightheld", "neutral_pairrank")
                }
            )
        assert list(docs) == data["ids"].tolist()
        with np.load(s / "distinct-evidence-v1/replay/orders" / file) as d:
            orders = d["mention"]
        for a in ARMS:
            data[a] = data["tight"].copy()
            data[a + "cost"] = data["tightcost"].copy()
            data[a + "held"] = np.zeros_like(data[a], bool)
        for i, (q, walk, route, order) in enumerate(
            zip(qs, walks["reads"], routes, orders, strict=True)
        ):
            ctl = data["tight"][i]
            shown = {k for k, j in pos.items() if ctl[j] <= 5}
            visible = {k for k in shown if ctl[pos[k]] <= 4}
            linked = set(route["Linked"])
            assert route["Starts"] == len(visible) and linked == {
                pairs[k] for k in visible if k in pairs
            }
            guided = set(route["Guided"])
            assert guided == linked.intersection(walk["pool"])
            eligible = {k for k in linked - shown if data["eligiblemask"][i, pos[k]]}
            assert all(parents[k] in visible for k in eligible)
            paid = int(data["tightcost"][i, 4])
            assert 0 < paid <= LIMIT
            room = LIMIT - paid
            counts, hits = gather(index, extract(*q), shown, eligible, pos, len(docs))
            assert hits.keys() <= eligible
            stats.update(counts)
            stats.update(
                questions=1,
                open_question=int(bool(counts["direct"])),
                open_context=int(bool(counts["derived"])),
                active=int(bool(hits)),
                eligible=len(eligible),
                no_eligible=int(not eligible),
                no_guided=int(not guided.intersection(eligible)),
                candidates=len(hits),
                no_path=int(not hits),
                enough=int(any(fees[k] <= min(room, 2000) for k in hits)),
            )
            record = {
                "scope": scope,
                "i": i,
                "counts": dict(counts),
                "hits": hits,
                "choices": {},
            }
            trace.append(record)
            if not hits:
                continue
            ranks = votes([reader.keys[j] for j in order])
            pool = votes(walk["pool"])
            boost = votes([k for k in walk["pool"] if k in guided])
            base = {k: ranks[parents[k]] + pool.get(k, 0) for k in eligible}
            used = {r[2] for rows in hits.values() for r in rows}
            used.update(
                k
                for rows in hits.values()
                for r in rows
                for addresses in r[7].values()
                for k, _ in addresses
            )
            movable = [
                k
                for k in shown
                if k in parents
                and ctl[pos[k]] == 5
                and parents[k] not in groups
                and k not in used
                and not data["tightheld"][i, pos[k]]
                and not correction(docs[k]["content"])
            ]
            movable.sort(
                key=lambda k: (ranks[parents[k]] + pool.get(k, 0) + boost.get(k, 0), k)
            )
            for a in ARMS:
                queue = priorities(
                    hits, base, {} if a == "local_only" else boost, a == "question_only"
                )
                if a == "rank_only":
                    queue = sorted(
                        eligible, key=lambda k: (-base[k] - boost.get(k, 0), k)
                    )
                k, old = purchase(queue, room, fees, movable if a == "swap" else ())
                record["choices"][a] = [k, old]
                outcomes[a].update(
                    triggered=1,
                    no_match=int(not queue),
                    offered=len(queue),
                    under_cap=int(any(fees[r] <= 2000 for r in queue)),
                    blocked=int(bool(queue) and not k),
                    added=int(bool(k)),
                    removed=int(bool(old)),
                    guided=int(k in guided),
                    bytes=fees[k] if k else 0,
                )
                if k is None:
                    continue
                assert k in eligible and k not in shown and fees[k] <= 2000
                if old:
                    assert old not in used and old in movable
                    data[a][i, pos[old]] = 255
                data[a][i, pos[k]] = 5
                data[a + "held"][i, pos[k]] = True
                cost = paid + fees[k] - (fees[old] if old else 0)
                assert 0 < cost <= LIMIT
                data[a + "cost"][i, 4] = cost
        np.savez_compressed(dest / file, **data)
        del index
    assert stats["questions"] == 2000
    save(out / "paths.csv", [dict(stats)])
    save(out / "bought.csv", [dict(arm=k, **v) for k, v in outcomes.items()])
    (out / "trace.json").write_text(json.dumps(trace, sort_keys=True))
    first = police.prior(t / "one", "ordinary")
    planner = Fiction(
        questions["fiction"],
        table(NOTES / "reports.csv"),
        {k: police.delivered(row) for k, row in first.items()},
    )
    report_pairs.run(
        s,
        t,
        w,
        x,
        z,
        prior,
        out,
        arms=("plain", "targeted", "question_only", "local_only"),
        rerank=lambda a, k, e, b: ("neutral_pair", b),
        planner=planner,
    )
    save(
        out / "report_paths.csv",
        [dict(stage=k, cap=c, **v) for (k, c), v in planner.stats.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
