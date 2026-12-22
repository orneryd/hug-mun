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
from examples import NOTES
from inventory import addresses
from measure import save
from read_events import load
from read_review import snapshot
from report_volume import grade_reports
from reports import table


def run(s, previous, prior, native, out):
    history = defaultdict(lambda: defaultdict(float))
    contrast = Counter()
    roles = defaultdict(Counter)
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
            traces = json.loads((out / "reads" / (scope + ".json")).read_text())
            with np.load(prior / "trial/order" / (scope + ".npz")) as z:
                data = dict(z)
            with np.load(previous / "trial/rows" / (scope + ".npz")) as z:
                data["kind"] = z["kind"]
                assert np.array_equal(data["dynamic"] > 0, z["broad"])
            assert data["ids"].tolist() == list(docs)
            tags = load(native / "features" / (scope + ".json"))["tags"]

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
                contrasts = row["added"]
                at = dict(zip(docs, data["dynamic"][i], strict=True))
                base = {k for k, v in at.items() if v}
                sets = {a: base | set(v) for a, v in contrasts.items()}
                sets["all"] = set(docs)
                assert sets["broad"] == base and len(sets["near"]) == len(
                    sets["activity"]
                )
                assert all(len(v) == row["cost"][a][0] for a, v in sets.items())
                targets["requests"] = []
                if not need:
                    targets["excluded_" + cat] = []
                for panel, lists in targets.items():
                    for arm, shown in sets.items():
                        hits = sum(bool(t & shown) for t in lists)
                        totals[panel, arm].update(
                            n=1,
                            required=len(lists),
                            hits=hits,
                            complete=int(bool(lists) and hits == len(lists)),
                            messages=len(shown),
                            bytes=row["cost"][arm][1],
                        )
                contrast.update(
                    questions=1,
                    guided=bool(row["guided"]),
                    named=bool(row["paths"]),
                    expanded=sets["activity"] != sets["direct"],
                    different=sets["near"] != sets["activity"],
                    replaced=len(sets["near"] - sets["activity"]),
                )
                if not need:
                    continue
                new = sets["activity"] - sets["direct"]
                for label, subset in [
                    ("direct", sets["direct"] - base),
                    ("local", sets["local"] - sets["direct"]),
                    ("bridge", sets["activity"] - sets["local"]),
                    ("near", sets["near"] - sets["direct"]),
                    ("missing", sets["all"] - sets["activity"]),
                ]:
                    for k in subset & need:
                        roles[label].update(["total", *tags[k]])
                a = need <= sets["activity"]
                z = need <= sets["near"]
                contrast.update(
                    wins=a and not z,
                    losses=z and not a,
                    changed_mapped=sets["near"] != sets["activity"],
                    mapped_expanded=bool(new),
                    activity_unique=len((sets["activity"] - sets["near"]) & need),
                    near_unique=len((sets["near"] - sets["activity"]) & need),
                )
                history[scope]["delta"] += int(a) - int(z)
                if row["when"]:
                    opened = {k for k, v in at.items() if 0 < v <= row["when"]}
                    for arm, extra in row["early"].items():
                        shown = opened | set(extra)
                        totals["early", arm].update(
                            n=1,
                            required=len(need),
                            hits=len(need & shown),
                            complete=int(need <= shown),
                            messages=len(shown),
                            bytes=sum(_fees[k] for k in shown),
                        )
    assert not inputs and len(history) == 100 and contrast["questions"] == 2000
    with (previous / "trial/coverage.csv").open() as f:
        for r in csv.DictReader(f):
            if r["arm"] == "broad":
                assert all(
                    int(r[k]) == totals[r["metric"], "broad"][k]
                    for k in ("n", "required", "complete", "hits")
                )
    assert (
        totals["early", "broad"]["n"] == 30
        and totals["early", "broad"]["complete"] == 29
    )
    rng = np.random.default_rng(20261222)
    sums = np.zeros(5000)
    for part in sorted({k.split("-")[0] for k in history}):
        arr = np.array(
            [history[h]["delta"] for h in sorted(history) if h.split("-")[0] == part]
        )
        sums += arr[rng.integers(len(arr), size=(5000, len(arr)))].sum(axis=1)
    contrast.update(
        gain=contrast["wins"] - contrast["losses"],
        low=np.percentile(sums, 2.5),
        high=np.percentile(sums, 97.5),
    )
    save(out / "matched.csv", [dict(contrast)])
    save(
        out / "results.csv",
        [{"panel": p, "arm": a, **v} for (p, a), v in sorted(totals.items())],
    )
    save(
        out / "roles.csv",
        [
            {
                "step": a,
                **{
                    k: v[k]
                    for k in [
                        "total",
                        "action",
                        "instruction",
                        "example",
                        "reply",
                        "dependent",
                    ]
                },
            }
            for a, v in sorted(roles.items())
        ],
    )
    grade_reports(out)
    labels = table(NOTES / "routes-key.csv")
    stats = defaultdict(Counter)
    for r in load(out / "incidents.json"):
        src = r["source"]
        same = {
            k
            for k, d in labels.items()
            if k != src and d["origin"] == k and d["entity"] == labels[src]["entity"]
        }
        shown = {src, *r["links"], *r["relays"]}
        early = set(r["early"])
        stats[r["stage"], r["arm"]].update(
            n=1,
            messages=len(shown),
            bytes=r["bytes"],
            same=len(shown & same),
            other=sum(labels[k]["entity"] != labels[src]["entity"] for k in shown),
            early=bool(early),
            early_same=len(same & early),
            early_other=sum(
                labels[k]["entity"] != labels[src]["entity"] for k in early
            ),
        )
    save(
        out / "sightings.csv",
        [{"stage": s, "arm": a, **v} for (s, a), v in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
