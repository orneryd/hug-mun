"""Apply the predecessor's metrics after sealing, including partial evidence."""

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
from measure import group_sources, save
from page import Reader
from sequence_score import chronology

from paths import ARMS, quote


def compare(s, out):
    spec = spec_from_file_location(
        "parent_assessment",
        Path(__file__).resolve().parents[1] / "parent-paths/audit.py",
    )
    audit = module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.ARMS = ARMS
    audit.run(s, out)


def excerpts(s, out, graph):
    counts = defaultdict(Counter)
    changes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for k, turns, labels in chats(s, True):
        index = defaultdict(list)
        for j, t in enumerate(turns, 1):
            index[t["id"]].append(t["role"][0] + str(j))
        r = Reader(s / "chain-reader-v1/final/chains", k)
        back = {
            x: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for x in pair
            if x
        }
        with np.load(out / "orders" / (k + ".npz")) as f:
            orders = dict(f)
        records = json.loads((out / "orders" / (k + ".json")).read_text())
        tasks = [(c, q) for c, qs in ast.literal_eval(labels).items() for q in qs]
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
        )
        frames = json.loads((graph / "spans" / (k + ".json")).read_text())["spans"]
        texts = {
            x["id"]: x["text"]
            for x in json.loads((out / "input" / (k + ".json")).read_text())["reports"]
        }
        oi = 0
        for i, ((cat, q), record) in enumerate(zip(tasks, records, strict=True)):
            raw = q.get("source_chat_ids")
            state, _ = sources(raw, index)
            if state in ("valid", "nonuser"):
                need = {back[index[x][0]] for x in flatten(raw)}
                for cap in [48, 96]:
                    ok = {a: int(need <= set(orders[a][i, :cap])) for a in ARMS}
                    for ref in ["discussion", "walk", "actions", "windows"]:
                        for group in ["all", cat]:
                            changes[cap, group, ref][k][0] += ok["spread"] - ok[ref]
                            changes[cap, group, ref][k][1] += 1
            if cat != "event_ordering":
                continue
            assert q == corrected[cat][oi]
            oi += 1
            groups = group_sources(q, turns)
            ref = q["rubric"]
            for mode in ["prefix", "bare", "context", "window", "full_report"]:
                parts = {}
                for src, (j, start) in record["spans"].items():
                    text = texts[src]
                    a, b, _ = (
                        quote(text, frames[src], j, start, mode)
                        if mode != "full_report"
                        else (0, len(text), None)
                    )
                    assert mode == "full_report" or b - a <= 240
                    parts[src] = [(a, b, text[a:b])]
                for arm in ARMS:
                    for cap in [24, 96]:
                        view = {
                            r.keys[j]: parts[r.keys[j]] for j in orders[arm][i, :cap]
                        }
                        ordered, possible = chronology(groups, ref, view)
                        counts[cap, arm, mode].update(
                            n=1,
                            items=len(ref),
                            ordered=ordered,
                            possible=possible,
                            complete=int(ordered == len(ref)),
                            no_hit=int(not possible),
                            rows=len(view),
                            empty=sum(not v[0][2] for v in view.values()),
                            characters=sum(len(v[0][2]) for v in view.values()),
                        )
        assert oi == len(corrected["event_ordering"])
    assert all(v["n"] == 200 and v["items"] == 1536 for v in counts.values())
    save(
        out / "excerpts.csv",
        [dict(cap=cap, arm=a, mode=m, **v) for (cap, a, m), v in counts.items()],
    )
    rows = []
    for (cap, group, ref), sample in changes.items():
        lo, hi = interval(sample)
        n = sum(v[1] for v in sample.values())
        net = sum(v[0] for v in sample.values())
        rows.append(
            {
                "cap": cap,
                "group": group,
                "reference": ref,
                "n": n,
                "spread_minus_ref": net,
                "delta_pp": round(100 * net / n, 3),
                "low": lo,
                "high": hi,
            }
        )
    save(out / "contrasts.csv", rows)


if __name__ == "__main__":
    s, out, graph = map(Path, sys.argv[1:])
    compare(s, out)
    excerpts(s, out, graph)
