"""Post-seal comparison and missed-address diagnostics. Never feed results back to ranking."""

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

from rank_names import ARMS


def run(s, graph, out):
    spec = spec_from_file_location(
        "parent_assessment",
        Path(__file__).resolve().parents[1] / "parent-paths/audit.py",
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ARMS
    audit.CAPS = (24, 48, 96, 120, 192, 384, "broad")
    audit.run(s, out)
    seq = defaultdict(Counter)
    gaps = defaultdict(Counter)
    groups = defaultdict(Counter)
    effects = defaultdict(dict)
    for k, ts, labels in chats(s, True):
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
        tasks = [(c, q) for c, qs in ast.literal_eval(labels).items() for q in qs]
        with np.load(out / "orders" / (k + ".npz")) as f:
            orders = dict(f)
        decisions = json.loads((out / "orders" / (k + ".json")).read_text())
        texts = {
            v["id"]: v["text"]
            for v in json.loads((graph / "input" / (k + ".json")).read_text())[
                "reports"
            ]
        }
        rows = json.loads(
            (s / "mention-units-v1/projected" / (k + ".json")).read_text()
        )["rows"]
        for qi, ((cat, q), d) in enumerate(zip(tasks, decisions, strict=True)):
            assert d["decision"] is None
            ids = q.get("source_chat_ids")
            state, refs = sources(ids, index)
            if state not in ("valid", "nonuser"):
                continue
            need = {back[index[x][0]] for x in flatten(ids)}
            base = set(orders["walk"][qi, :96])
            missed = need - base
            direct = set(d["paths"]["enclosing"]["direct"])
            local = direct | set(d["paths"]["enclosing"]["adjacent"])
            assert bool(direct) == bool(d["preferred"])
            bucket = (
                "none"
                if not direct
                else "nested"
                if len(d["preferred"]) < len(d["spans"])
                else "simple"
            )
            walk120 = set(orders["walk"][qi, :120])
            via120 = set(orders["extra"][qi, :120])
            all96 = set(orders["all_names"][qi, :96])
            pref96 = set(orders["enclosing"][qi, :96])
            assert base <= via120
            for name, m, n in [
                ("enclosing_all", pref96, all96),
                ("selective_extra", via120, walk120),
            ]:
                a = effects[name].setdefault(k, [0, 0])
                a[0] += int(need <= m) - int(need <= n)
                a[1] += 1
            for name in ("all", bucket):
                groups[name].update(
                    n=1,
                    walk96=int(not missed),
                    all96=int(need <= all96),
                    preferred96=int(need <= pref96),
                    walk120=int(need <= walk120),
                    extra120=int(need <= via120),
                    changed96=int(pref96 != all96),
                    changed120=int(via120 != walk120),
                )
            if missed:
                for name in ("all", cat, state, bucket):
                    gaps[name].update(
                        incomplete=1,
                        addresses=len(missed),
                        same_name=len(missed & direct),
                        plus_adjacent=len(missed & local),
                        all_reachable=int(missed <= local),
                        none_reachable=int(not missed & local),
                        walk_filled=int(need <= walk120),
                        extra_filled=int(need <= via120),
                        outside_384=int(not need <= set(orders["walk"][qi, :384])),
                    )
            if cat == "event_ordering":
                assert state == "valid"
                ref = q["rubric"]
                for cap, pages in [
                    (96, {"walk": base, "all_names": all96, "enclosing": pref96}),
                    (120, {"walk": walk120, "extra": via120}),
                ]:
                    for mode, page in pages.items():
                        available = refs & {r.keys[i] for i in page}
                        score = matches(ref, units(texts, rows, sorted(available)))[
                            "passage"
                        ]
                        seq[cap, mode].update(
                            n=1,
                            complete=int(score == len(ref)),
                            matched=score,
                            items=len(ref),
                        )
    assert (
        groups["all"]["n"] == 1733
        and gaps["all"]["incomplete"] == 535
        and seq[96, "walk"]["matched"] == 612
    )
    save(out / "sequence.csv", [dict(cap=c, arm=a, **v) for (c, a), v in seq.items()])
    save(out / "gaps.csv", [dict(group=a, **v) for a, v in gaps.items()])
    save(out / "groups.csv", [dict(group=a, **v) for a, v in groups.items()])
    contrasts = []
    for name, delta in effects.items():
        lo, hi = interval(delta)
        contrasts.append(
            {
                "contrast": name,
                "net": sum(x for x, n in delta.values()),
                "n": sum(n for x, n in delta.values()),
                "low": lo,
                "high": hi,
            }
        )
    save(out / "contrasts.csv", contrasts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
