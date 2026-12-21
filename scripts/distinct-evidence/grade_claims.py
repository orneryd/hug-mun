"""Diagnostics on sealed pages only. Never feed annotations into ranking."""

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

from inventory import addresses
from select_claims import ARMS


def bounds(candidates, visible):
    assert candidates and all(candidates)
    return (
        all(set(x) <= visible for x in candidates),
        all(bool(set(x) & visible) for x in candidates),
    )


def spill(walk, order):
    prefix = dict.fromkeys(walk[:96])
    prefix.update(dict.fromkeys(order[:120]))
    return list(prefix)[:120]


def grade(s, out):
    spec = spec_from_file_location(
        "prior_audit", Path(__file__).resolve().parents[1] / "parent-paths/audit.py"
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ARMS
    audit.CAPS = (96, 120)
    audit.run(s, out)
    tally = defaultdict(Counter)
    warning = defaultdict(Counter)
    movement = defaultdict(Counter)
    ordercheck = defaultdict(Counter)
    effect = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for k, ts, meta in chats(s, True):
        index, _ = addresses(ts)
        r = Reader(s / "chain-reader-v1/final/chains", k)
        file = k + ".json"
        traces = json.loads((out / "orders" / file).read_text())
        with np.load(out / "orders" / (k + ".npz")) as f:
            orders = dict(f)
        texts = {
            x["id"]: x["text"]
            for x in json.loads((out / "input" / file).read_text())["reports"]
        }
        rows = json.loads((s / "mention-units-v1/projected" / file).read_text())["rows"]
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        for i, ((cat, q), trace) in enumerate(zip(tasks, traces, strict=True)):
            assert trace["decision"] is None
            ids = q.get("source_chat_ids")
            status, refs = sources(ids, index)
            for arm, flags in trace["flags"].items():
                group = "abstention" if cat == "abstention" else "other"
                warning[group, arm].update(n=1, **{x: int(v) for x, v in flags.items()})
            if ids is None:
                continue
            candidates = [index[x] for x in set(flatten(ids))]
            if not candidates or not all(candidates):
                continue
            need = {x[0] for x in candidates}
            for policy in ("96", "120", "append"):
                bases = {}
                for arm in ARMS:
                    chosen = (
                        spill(orders["walk"][i], orders[arm][i])
                        if policy == "append"
                        else orders[arm][i, : int(policy)]
                    )
                    page = {x for j in chosen for x in (r.keys[j], r.replies[j]) if x}
                    if status not in ("valid", "nonuser"):
                        lower, upper = bounds(candidates, page)
                        tally[policy, arm, status].update(
                            n=1,
                            all_options=int(lower),
                            one_per_id=int(upper),
                            depends=int(upper and not lower),
                            none_possible=int(not upper),
                        )
                        continue
                    if policy == "96" and cat == "event_ordering":
                        ref = q["rubric"]
                        m = matches(ref, units(texts, rows, sorted(refs & page)))[
                            "passage"
                        ]
                        ordercheck[arm].update(
                            n=1, items=len(ref), matched=m, complete=int(m == len(ref))
                        )
                    ok = int(need <= page)
                    if arm in ("walk", "mention"):
                        bases[arm] = page
                    if arm == "walk":
                        continue
                    refpage = bases["walk" if arm == "mention" else "mention"]
                    baseok = int(need <= refpage)
                    lost = (need & refpage) - page
                    new = (need & page) - refpage
                    movement[policy, arm].update(
                        n=1,
                        complete=ok,
                        prior=baseok,
                        found=len(need & page),
                        wins=int(ok > baseok),
                        losses=int(ok < baseok),
                        different=int(page != refpage),
                        lost=len(lost),
                        lost_reply=sum(x.startswith("a") for x in lost),
                        added=len(new),
                        added_reply=sum(x.startswith("a") for x in new),
                        read=len(page),
                    )
                    effect[policy, arm][k][0] += ok - baseok
                    effect[policy, arm][k][1] += 1
    results = []
    for (p, a), v in movement.items():
        lo, hi = interval(effect[p, a])
        results.append(dict(policy=p, arm=a, **v, low=lo, high=hi))
    assert (
        movement["96", "mention"]["complete"] == 1211
        and movement["append", "mention"]["complete"] == 1260
    )
    save(out / "change.csv", results)
    save(
        out / "candidates.csv",
        [dict(policy=p, arm=a, status=t, **v) for (p, a, t), v in tally.items()],
    )
    save(
        out / "signals.csv",
        [dict(group=t, arm=a, **v) for (t, a), v in warning.items()],
    )
    save(out / "passages.csv", [dict(arm=a, **v) for a, v in ordercheck.items()])


if __name__ == "__main__":
    grade(*map(Path, sys.argv[1:]))
