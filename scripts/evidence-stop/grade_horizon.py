"""Replay compact continuation logs and check when the last cited source arrived."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from grade_spans import delivered, targets
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader

from horizon import END, STRATEGIES
from prefix_limits import Prefixes, report_limits
from stop_read import DEPTH, PAGE


def run(s, out, native):
    prefixes = Prefixes()
    dest = out / "analysis"
    dest.mkdir()
    rows = defaultdict(Counter)
    targets_out = defaultdict(Counter)
    activity = defaultdict(Counter)
    hist = defaultdict(Counter)
    data = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            scope = graph["scope"]
            ts, meta = data.pop(scope)
            index, docs = addresses(ts)
            prices = {
                k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
                for k, t in docs.items()
            }
            total = sum(prices.values())
            name = scope + ".json"
            reader = Reader(s / "chain-reader-v1/final/chains", scope)
            parents = {
                a: u for u, a in zip(reader.keys, reader.replies, strict=True) if a
            }
            v = defaultdict(set)
            for x in graph["values"]:
                v[x[0]].add(tuple(x[3:5]))
            paths = json.loads((out / "horizon" / name).read_text())
            previous = json.loads((out / "results" / name).read_text())
            traces = json.loads((out / "traces" / name).read_text())
            with np.load(
                s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")
            ) as z:
                orders = z["mention"]
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            for (cat, q, alt), cases, before, seq, trace in zip(
                tasks, paths, previous, orders, traces, strict=True
            ):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(ids, index)
                mapped = status in ("valid", "nonuser")
                need = {index[i][0] for i in flatten(ids)} if mapped else set()
                choices = (
                    [set(index[i]) for i in set(flatten(ids)) if index.get(i)]
                    if status == "ambiguous"
                    else []
                )
                required = {
                    k: p
                    for p, i in enumerate(seq, 1)
                    for k in (reader.keys[i], reader.replies[i])
                    if k in need
                }
                versions = [("original", q), ("corrected", alt)]
                panels = {}
                if status == "nonuser":
                    panels = targets(versions, need, docs, parents)
                if status == "valid":
                    possible = set().union(*(v[k] for k in refs)) - literals(
                        [q["question"]]
                    )
                    for version, t in versions:
                        panels[version, "user_literal"] = {
                            val: [(k, 0, 0) for k in refs if val in v[k]]
                            for val in possible & literals(t["rubric"])
                        }
                for cap in LIMITS:
                    base = before[str(cap)]["full"]
                    prefixes.inspect(
                        scope,
                        cap,
                        base["opened"],
                        cases[str(cap)],
                        prices,
                        total,
                        need,
                        choices,
                        cat,
                        panels,
                    )
                    base_seen = set(base["opened"])
                    path = trace[str(cap)]["guided"][:-1]
                    activity[cap, "guidance"].update(
                        queries=1,
                        steps=len(path),
                        eligible=sum(x["eligible"] > 0 for x in path),
                        favored=sum(x["favored"] for x in path),
                        changed=int(
                            before[str(cap)]["guided"]["opened"] != base["opened"]
                        ),
                    )
                    results = {}
                    for policy in STRATEGIES:
                        seen = base_seen.copy()
                        cost = base["bytes"]
                        threshold = cost if mapped and need <= seen else None
                        for j, portion in enumerate(
                            [[]] + cases[str(cap)][policy], DEPTH
                        ):
                            if portion:
                                assert seen.isdisjoint(portion) and len(
                                    set(portion)
                                ) == len(portion)
                                charge = sum(prices[k] for k in portion)
                                assert charge <= PAGE
                                cost += charge
                                seen.update(portion)
                            if mapped and threshold is None and need <= seen:
                                threshold = cost
                            if j not in (DEPTH, 16, END):
                                continue
                            activity[cap, policy + str(j)].update(
                                n=1,
                                bytes=cost,
                                whole=int(len(seen) == len(docs)),
                                no_answer=int(cat == "abstention"),
                                ambiguous=int(bool(choices)),
                                all_alternatives=int(
                                    bool(choices) and all(x <= seen for x in choices)
                                ),
                                any_alternative=int(
                                    bool(choices) and all(x & seen for x in choices)
                                ),
                            )
                            if not mapped:
                                continue
                            hit = int(need <= seen)
                            results[policy, j] = hit
                            missed = need - seen
                            for group in ("all", status, cat, scope.split("-")[0]):
                                rows[cap, j, policy, group].update(
                                    n=1,
                                    complete=hit,
                                    needed=len(need),
                                    got=len(need & seen),
                                    opened=len(seen),
                                    bytes=cost,
                                    whole=int(len(seen) == len(docs)),
                                    within_half=int(
                                        threshold is not None and 2 * threshold <= total
                                    ),
                                    whole_to_hit=int(threshold == total),
                                    outside=int(
                                        any(required[k] > cap // 128 for k in missed)
                                    ),
                                    oversized=int(
                                        any(prices[k] > PAGE for k in missed)
                                    ),
                                    fresh=int(hit and not need <= base_seen),
                                )
                            for (ver, metric), panel in panels.items():
                                if not panel:
                                    continue
                                got = sum(
                                    delivered(loc, seen, {}) for loc in panel.values()
                                )
                                targets_out[cap, j, policy, ver, metric].update(
                                    n=1,
                                    complete=int(got == len(panel)),
                                    targets=len(panel),
                                    found=got,
                                )
                        assert j == END
                    if mapped:
                        for j in (16, END):
                            for control in ("fixed", "rank"):
                                hist[scope][cap, "wide_" + str(j), control] += (
                                    results["wide", j] - results[control, j]
                                )
    assert not data
    assert all(x["n"] == 1733 for (*_, g), x in rows.items() if g == "all")
    assert all(x["whole"] <= x["complete"] for x in rows.values())
    save(
        dest / "sources.csv",
        [
            dict(cap=b, reads=j, policy=p, group=g, **v)
            for (b, j, p, g), v in rows.items()
        ],
    )
    save(
        dest / "details.csv",
        [
            dict(cap=b, reads=j, policy=p, version=t, metric=m, **v)
            for (b, j, p, t, m), v in targets_out.items()
        ],
    )
    for label, guide in [("guidance", True), ("access", False)]:
        save(
            dest / (label + ".csv"),
            [
                dict(cap=b, policy=p, **v)
                for (b, p), v in activity.items()
                if (p == "guidance") == guide
            ],
        )
    bootstrap(hist, dest)
    prefixes.finish(out / "prefix")
    report_limits(native, out / "prefix")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
