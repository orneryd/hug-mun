"""Audit sealed whole-row deliveries using the two existing rubric panels."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from bind_event import ARMS
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from inventory import addresses
from measure import save
from read_review import snapshot
from report_events import grade


def run(s, previous, prior, out):
    history = defaultdict(lambda: defaultdict(float))
    paired = defaultdict(Counter)
    reasons = Counter()
    extra = Counter()
    totals = defaultdict(Counter)
    inputs = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for item in map(json.loads, f):
            scope = item["scope"]
            ts, meta = inputs.pop(scope)
            _, docs, parents, _, _groups, _fees = snapshot(s, scope, ts)
            ix, _ = addresses(ts)
            values = defaultdict(list)
            for k, *rest in item["values"]:
                values[k].append(rest)
            newer = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            questions = [
                (cat, q, b)
                for cat, qs in ast.literal_eval(meta).items()
                for q, b in zip(qs, newer[cat], strict=True)
            ]
            traces = json.loads((out / "events" / (scope + ".json")).read_text())
            with np.load(prior / "trial/order" / (scope + ".npz")) as z:
                data = dict(z)
            with np.load(previous / "trial/rows" / (scope + ".npz")) as z:
                data["kind"] = z["kind"]
                assert np.array_equal(data["dynamic"] > 0, z["broad"])
            assert data["ids"].tolist() == list(docs)
            loc = {k: i for i, k in enumerate(docs)}

            for i, (cat, q, b) in enumerate(questions):
                raw = q.get("source_chat_ids")
                assert (
                    raw == b.get("source_chat_ids") and q["question"] == b["question"]
                )
                status, _ = sources(raw, ix)
                need = (
                    {ix[x][0] for x in flatten(raw)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                panels = panels_for(
                    [("original", q), ("corrected", b)],
                    docs,
                    parents,
                    values,
                    need,
                    status,
                )
                targets = {
                    v + "_" + m: [{k for k, *_ in rows} for rows in panel.values()]
                    for (v, m), panel in panels.items()
                    if panel
                }
                if need:
                    items = [{k} for k in sorted(need)]
                    targets.update(full=items)
                    targets[cat] = items
                    targets[
                        "has_reply" if need.intersection(parents) else "user_only"
                    ] = items

                    if data["kind"][i] != "none":
                        targets["ranged"] = items
                        if cat == "event_ordering":
                            targets["ordering_range"] = items
                row = traces[i]
                when = row["stop"]
                times = data["dynamic"][i]
                cost = row["total"]
                more = set(row["extra"])
                reasons[row["reason"]] += 1
                assert cost == int(times.max()) and when["fields"] == data["meta"][i, 3]
                assert all(not times[loc[k]] for k in more)
                extra.update(
                    questions=1,
                    expanded=int(bool(more)),
                    messages=len(more),
                    bytes=row["charge"],
                    outside=row["outside"],
                    members=row["members"],
                )
                if not need:
                    targets["excluded_" + cat] = []
                for panel, sets in targets.items():
                    prices = [
                        min((int(times[loc[k]]) for k in g if times[loc[k]]), default=0)
                        for g in sets
                    ]
                    base = sum(bool(v) for v in prices)
                    full = base == len(sets) and bool(sets)
                    added = sum(
                        bool(g & more) and not v
                        for g, v in zip(sets, prices, strict=True)
                    )
                    for a in (*ARMS, "broad", "follow"):
                        cut = when.get(a, 0)
                        spent = cut or cost
                        hits = sum(0 < v <= spent for v in prices) + (
                            added if a == "follow" else 0
                        )
                        done = hits == len(sets) and bool(sets)
                        totals[panel, a].update(
                            n=1,
                            required=len(sets),
                            hits=hits,
                            complete=int(done),
                            triggered=int(bool(cut)),
                            before_end=int(0 < cut < cost),
                            available_at_trigger=int(cut and done),
                            premature=int(cut and hits < base),
                            broken=int(full and not done),
                            saved_bytes=cost - spent,
                            extra_bytes=row["charge"] if a == "follow" else 0,
                            total_bytes=cost,
                        )
                    if panel == "full":
                        history[scope]["n"] += 1
                        for a in ARMS[1:]:
                            if not when[a]:
                                continue
                            for ref in ARMS[: ARMS.index(a)]:
                                assert 0 < when[ref] <= when[a]
                                early = sum(0 < v <= when[ref] for v in prices)
                                late = sum(0 < v <= when[a] for v in prices)
                                paired[ref, a].update(
                                    n=1,
                                    full=int(full),
                                    lost_before=int(full and early < base),
                                    lost_after=int(full and late < base),
                                    missing_before=base - early,
                                    missing_after=base - late,
                                    delayed=int(when[a] > when[ref]),
                                    additional_bytes=when[a] - when[ref],
                                )
                            if a == "bound":
                                history[scope]["both"] += 1
                                history[scope]["recover"] += int(
                                    full
                                    and max(prices) > when["fields"]
                                    and max(prices) <= when[a]
                                )
    assert not inputs and len(history) == 100 and extra["questions"] == 2000
    with (previous / "trial/coverage.csv").open() as f:
        for r in csv.DictReader(f):
            if r["arm"] == "broad":
                assert all(
                    int(r[k]) == totals[r["metric"], "broad"][k]
                    for k in ("n", "required", "complete", "hits")
                )
    assert totals["full", "fields"]["broken"] == 923
    save(
        out / "results.csv",
        [dict(panel=m, arm=a, **v) for (m, a), v in sorted(totals.items())],
    )
    save(
        out / "matched.csv",
        [dict(control=r, arm=a, **v) for (r, a), v in sorted(paired.items())],
    )
    save(
        out / "routing.csv", [{"reason": r, "n": n} for r, n in sorted(reasons.items())]
    )
    save(out / "added.csv", [dict(extra)])
    rng = np.random.default_rng(20261222)
    samples = np.zeros((5000, 2))
    for part in sorted({k.split("-")[0] for k in history}):
        arr = np.array(
            [
                [history[h]["both"], history[h]["recover"]]
                for h in sorted(history)
                if h.split("-")[0] == part
            ]
        )
        samples += arr[rng.integers(len(arr), size=(5000, len(arr)))].sum(axis=1)
    assert samples[:, 0].min() > 0
    frac = samples[:, 1] / samples[:, 0]
    save(
        out / "bootstrap.csv",
        [
            {
                "mean": round(frac.mean(), 6),
                "low": round(np.percentile(frac, 2.5), 6),
                "high": round(np.percentile(frac, 97.5), 6),
            }
        ],
    )
    grade(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
