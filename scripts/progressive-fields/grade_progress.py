"""Audit sealed whole-row deliveries using the two existing rubric panels."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from field_reports import grade_views
from inventory import addresses
from measure import save
from read_review import snapshot
from schedule_reads import POLICIES


def run(s, previous, out):
    history = defaultdict(lambda: defaultdict(float))
    records = defaultdict(list)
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
            with np.load(out / "order" / (scope + ".npz")) as z:
                data = dict(z)
            with np.load(previous / "trial/rows" / (scope + ".npz")) as z:
                data["kind"] = z["kind"]
                for arm in POLICIES:
                    assert np.array_equal(data[arm] > 0, z["broad"])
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
                    cited = [loc[k] for k in need]

                    if data["kind"][i] != "none":
                        targets["ranged"] = items
                        if cat == "event_ordering":
                            targets["ordering_range"] = items
                for j, arm in enumerate(POLICIES):
                    at = data[arm][i]
                    _goal, total, _count = data["meta"][i, :3]
                    stop, left, _steps = map(
                        int, data["meta"][i, 3 + 3 * j : 6 + 3 * j]
                    )
                    total = int(total)
                    assert total == int(at.max()) and (bool(left) != bool(stop))
                    for panel, sets in targets.items():
                        times = [
                            min(
                                (int(at[loc[k]]) for k in group if at[loc[k]]),
                                default=0,
                            )
                            for group in sets
                        ]
                        hits = sum(t > 0 for t in times)
                        done = hits == len(times)
                        boundary = max(times) if done else 0
                        hypothetical = stop or total
                        seen = sum(0 < t <= hypothetical for t in times)
                        totals[panel, arm].update(
                            n=1,
                            required=len(times),
                            hits=hits,
                            complete=int(done),
                            filled=int(stop > 0),
                            would_lose=hits - seen,
                            would_break=int(done and seen != hits),
                            false_complete=int(stop > 0 and seen != len(times)),
                            at_stop=int(stop > 0 and seen == len(times)),
                            half=int(done and 2 * boundary <= total),
                        )
                        if done:
                            records[panel, arm].append((scope, boundary, total))
                    if need and at[cited].all():
                        history[scope][arm] += max(int(at[k]) for k in cited) / total
                        if j == 0:
                            history[scope]["n"] += 1
                    if not need:
                        totals["excluded_" + cat, arm].update(n=1, filled=int(stop > 0))
            history[scope]["n"] += 0
    assert not inputs and len(history) == 100
    rows = []
    for (panel, a), v in sorted(totals.items()):
        if panel.startswith("excluded_"):
            continue
        costs = records[panel, a]
        ref = records[panel, "dynamic"]
        assert len(ref) == len(costs)
        shares = [b / t for _, b, t in costs]
        delta = [
            b - r
            for (h, b, t), (u, r, vv) in zip(costs, ref, strict=True)
            if (h, t) == (u, vv)
        ]
        assert len(delta) == len(costs)
        rows.append(
            dict(
                panel=panel,
                arm=a,
                **v,
                mean_pct=round(100 * np.mean(shares), 5) if costs else "",
                median_pct=round(100 * np.median(shares), 5) if costs else "",
                to_last=sum(b for _, b, t in costs),
                total_bytes=sum(t for _, b, t in costs),
                dynamic_earlier=sum(x > 0 for x in delta),
                dynamic_later=sum(x < 0 for x in delta),
            )
        )
    with (previous / "trial/coverage.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"] == "broad":
                for arm in POLICIES:
                    assert all(
                        totals[row["metric"], arm][k] == int(row[k])
                        for k in ("n", "complete", "hits", "required")
                    )
    save(out / "progress.csv", rows)
    save(
        out / "excluded.csv",
        [
            dict(panel=k, arm=a, **v)
            for (k, a), v in sorted(totals.items())
            if k.startswith("excluded_")
        ],
    )
    rng = np.random.default_rng(20261222)
    samples = np.zeros((5000, len(POLICIES) + 1))
    for part in sorted({k.split("-")[0] for k in history}):
        arr = np.array(
            [
                [history[k][a] for a in (*POLICIES, "n")]
                for k in sorted(history)
                if k.split("-")[0] == part
            ]
        )
        samples += arr[rng.integers(len(arr), size=(5000, len(arr)))].sum(axis=1)
    pairs = []
    for j, a in enumerate(POLICIES):
        dif = 100 * (samples[:, j] - samples[:, 0]) / samples[:, -1]
        pairs.append(
            {
                "comparison": a,
                "low": round(np.percentile(dif, 2.5), 5),
                "high": round(np.percentile(dif, 97.5), 5),
            }
        )
    save(out / "paired.csv", pairs)
    grade_views(out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
