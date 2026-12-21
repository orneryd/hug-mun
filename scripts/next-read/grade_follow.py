"""Grade sealed requests against both overlays. Never expose evaluation to the planner."""

import ast
import json
import sys
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_units import matches, units
from measure import save
from page import Reader

from follow_rank import ARMS


def run(s, graph, out):
    spec = spec_from_file_location(
        "parent_assessment",
        Path(__file__).resolve().parents[1] / "parent-paths/audit.py",
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ARMS
    audit.CAPS = (96, 120)
    for cap in (96, 120):
        audit.run(s, out / str(cap))
    sequence = defaultdict(Counter)
    changed = defaultdict(Counter)
    paths = defaultdict(Counter)
    ceilings = defaultdict(Counter)
    contrast = defaultdict(lambda: defaultdict(lambda: [0, 0]))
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
        groups = np.array([r.episode[u] for u in r.keys])
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        file = k + ".json"
        native = json.loads((graph / "projected" / file).read_text())["more"]
        restart = json.loads((graph / "restart" / file).read_text())["more"]
        texts = {
            x["id"]: x["text"]
            for x in json.loads((graph / "input" / file).read_text())["reports"]
        }
        rows = json.loads((s / "mention-units-v1/projected" / file).read_text())["rows"]
        for cap in (96, 120):
            dest = out / str(cap) / "orders"
            with np.load(dest / (k + ".npz")) as f:
                orders = dict(f)
            traces = json.loads((dest / file).read_text())
            for qi, ((cat, q), trace) in enumerate(zip(tasks, traces, strict=True)):
                assert trace["decision"] is None
                ids = q.get("source_chat_ids")
                state, refs = sources(ids, index)
                if state not in ("valid", "nonuser"):
                    continue
                needed = {back[index[x][0]] for x in flatten(ids)}
                seed = set(orders["walk"][qi, : cap - 24])
                seen = set(groups[list(seed)])
                choices = {a: set(w[qi, :cap]) for a, w in orders.items()}
                base = choices["walk"]
                complete = {a: int(needed <= page) for a, page in choices.items()}
                done = bool(complete["walk"])
                position = 2 * qi + int(cap == 120)
                h = dict(native[position])
                for i, name in enumerate(("new_whole", "new_part")):
                    step = restart[2 * position + i]
                    if "new" in step:
                        h[name] = step["new"]
                missing = needed - base
                if missing:
                    pools = {}
                    for mode, typ, ch in (
                        ("same", "whole", "guided"),
                        ("focused", "part", "guided"),
                        ("global", "part", "wide"),
                        ("global_repeat", "whole", "wide"),
                        ("new_whole", "new_whole", "guided"),
                        ("new_part", "new_part", "guided"),
                    ):
                        candidate = {back[u] for u in h[typ][ch]} if typ in h else set()
                        pools[mode] = candidate
                        paths[cap, mode].update(
                            n=1,
                            requested=int(typ in h),
                            needed=len(missing),
                            hit=len(candidate & missing),
                            any=int(bool(missing & candidate)),
                            all=int(missing <= candidate),
                            outside=len(
                                {
                                    i
                                    for i in candidate & missing
                                    if groups[i] not in seen
                                }
                            ),
                        )
                ceilings[cap].update(
                    n=1,
                    baseline=int(done),
                    seed=int(needed <= seed),
                    primary=int(
                        any(complete[a] for a in ("walk", "repeat", "fragment", "pool"))
                    ),
                    one_policy=int(any(complete.values())),
                    combined=int(needed <= set.union(*choices.values())),
                    active=int(trace["active"]),
                )
                for arm, chosen in choices.items():
                    assert seed <= chosen
                    additions = chosen - base
                    correct = additions & needed
                    gone = (base - chosen) & needed
                    record = trace["paths"][arm]
                    assert additions == set(record["added"])
                    changed[cap, arm].update(
                        n=1,
                        active=int(trace["active"]),
                        covered=int(record["covered"]),
                        newly_covered=int(
                            record["covered"] and not trace["paths"]["walk"]["covered"]
                        ),
                        changed=int(chosen != base),
                        added=len(additions),
                        relevant=len(correct),
                        new_topic=len({i for i in correct if groups[i] not in seen}),
                        lost=len(gone),
                        wins=int(complete[arm] and not done),
                        losses=int(done and not complete[arm]),
                    )
                    if cat == "event_ordering":
                        ref = q["rubric"]
                        avail = sorted(refs & {r.keys[i] for i in chosen})
                        m = matches(ref, units(texts, rows, avail))["passage"]
                        sequence[cap, arm].update(
                            n=1, items=len(ref), matched=m, complete=int(m == len(ref))
                        )
                v = contrast[cap][k]
                v[0] += complete["fragment"] - complete["repeat"]
                v[1] += 1
    assert ceilings[96]["baseline"] == 1198 and ceilings[120]["baseline"] == 1260
    for name, table in [("sequence", sequence), ("changes", changed), ("pool", paths)]:
        save(
            out / (name + ".csv"),
            [dict(cap=c, arm=a, **v) for (c, a), v in table.items()],
        )
    save(out / "ceiling.csv", [dict(cap=c, **v) for c, v in ceilings.items()])
    effects = []
    for cap, d in contrast.items():
        lo, hi = interval(d)
        effects.append(
            {
                "cap": cap,
                "net": sum(v[0] for v in d.values()),
                "n": sum(v[1] for v in d.values()),
                "lo": lo,
                "hi": hi,
            }
        )
    save(out / "contrast.csv", effects)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
