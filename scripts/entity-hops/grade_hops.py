"""Score only sealed rankings. Treat source addresses and exchanges separately."""

import ast
import json
import sys
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_units import matches, units
from measure import save
from page import Reader

from rank_hops import ARMS


def report(s, out):
    spec = spec_from_file_location(
        "prior_audit", Path(__file__).resolve().parents[1] / "parent-paths/audit.py"
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ARMS
    audit.CAPS = (24, 48, 96, 120, 192, 384, "broad")
    audit.run(s, out)
    totals = defaultdict(Counter)
    sequence = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(ts, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for x in pair
            if x
        }
        group = [r.episode[x] for x in r.keys]
        opening = {back[e[0]] for e in r.links["episodes"]}
        tasks = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        file = k + ".json"
        traces = json.loads((out / "orders" / file).read_text())
        rows = json.loads((s / "mention-units-v1/projected" / file).read_text())["rows"]
        texts = {
            x["id"]: x["text"]
            for x in json.loads((out / "input" / file).read_text())["reports"]
        }
        with np.load(out / "orders" / (k + ".npz")) as f:
            orders = dict(f)
        for i, ((cat, q), trace) in enumerate(zip(tasks, traces, strict=True)):
            assert trace["decision"] is None
            ids = q.get("source_chat_ids")
            state, refs = sources(ids, index)
            if state not in ("valid", "nonuser"):
                continue
            need = {back[index[x][0]] for x in flatten(ids)}
            base = set(orders["walk"][i, :96])
            touched = {group[j] for j in base}
            missing = need - base
            for a, o in orders.items():
                chosen = set(o[i, :96])
                hit = chosen & missing
                if a == "walk" or a.startswith("broad_") and not trace["broad"]:
                    pool = set()
                elif a.endswith("start"):
                    pool = opening
                else:
                    pool = set(map(int, trace[a.removeprefix("broad_")]))
                assert hit <= pool
                for category in ["all", cat]:
                    totals[a, category].update(
                        n=1,
                        missing_sets=int(bool(missing)),
                        missing=len(missing),
                        pool=len(pool - base),
                        reachable=len(missing & pool),
                        all_reachable=int(bool(missing) and missing <= pool),
                        gained=len(hit),
                        new_discussion=sum(group[j] not in touched for j in hit),
                        lost=len(need & (base - chosen)),
                        missed_openers=len(missing & opening),
                    )
                if cat == "event_ordering":
                    avail = sorted(refs & {r.keys[j] for j in chosen})
                    rubric = q["rubric"]
                    m = matches(rubric, units(texts, rows, avail))["passage"]
                    sequence[a].update(
                        n=1,
                        items=len(rubric),
                        matched=m,
                        complete=int(m == len(rubric)),
                    )
    save(
        out / "reach.csv",
        [dict(arm=a, category=c, **v) for (a, c), v in totals.items()],
    )
    save(out / "passages.csv", [dict(arm=a, **v) for a, v in sequence.items()])


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))
