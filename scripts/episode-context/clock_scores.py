"""Score the unchanged question set and separately replay attribution on fictional reports."""

import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from hint_duration import days
from identity_slots_dates import verify
from intact_score import paired
from literal_scores import hit, outcomes
from measure import files, save, unpack
from prior_score import directed, pair_hit, pair_targets
from reader import load
from resolve_audit import labels

from clock_trial import MODES, reorder
from echoes import unique
from episodes import table


def calendar(s, lit, out, decisions):
    stats = defaultdict(list)
    picks = defaultdict(list)
    for key, q, _, groups in labels(s / "beam-full-2026-12-17"):
        scope, idx = key.rsplit("-", 1)
        rows = load(lit / "lists" / (scope + ".json"))
        [name] = [n for n, r in rows.items() if r["q"] == q["question"]]
        alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")[
            "temporal_reasoning"
        ][int(idx) - 1]
        assert alt["question"] == q["question"]
        for v, rub in [("original", q), ("corrected", alt)]:
            expected = days(rub["rubric"][0])
            if expected is None:
                continue
            obj = decisions.get(name, {})
            for route in ("Pair", "split"):
                baseline = obj.get(route + "baseline", {}).get("addresses")
                for mode in MODES:
                    rec = obj.get(route + mode, {})
                    current = rec.get("addresses")
                    pair = int(hit(current or [], groups))
                    picks[v, route, mode].append((int(current != baseline), pair))
                    for conditional in (0, 1):
                        value = (
                            rec.get("days") if conditional or rec.get("years") else None
                        )
                        stats[v, route, mode, conditional].append((value, expected))
    rows = []
    for (v, r, m, c), obs in stats.items():
        changes, both = zip(*picks[v, r, m], strict=True)
        assert len(obs) == 121
        rows.append(
            {
                "version": v,
                "route": r,
                "mode": m,
                "conditional": c,
                "changed": sum(changes),
                "both": sum(both),
                **outcomes(obs),
            }
        )
    save(out / "days.csv", rows)


def updates(s, out, predictions):
    src = s / "beam-full-2026-12-17/sources"
    counts = defaultdict(dict)
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for block in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = block.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            idx = defaultdict(list)
            for i, t in enumerate(unpack(raw["chat"]), 1):
                idx[t["id"]].append(("u" if t["role"] == "user" else "a") + str(i))
            tasks = [
                (cat, q)
                for cat, qs in ast.literal_eval(raw["probing_questions"]).items()
                for q in qs
            ]
            alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            for j, ((cat, q), b) in enumerate(zip(tasks, blind, strict=True), 1):
                if cat != "knowledge_update":
                    continue
                assert b["question"] == q["question"]
                [other] = [t for t in alt[cat] if t["question"] == q["question"]]
                assert other.get("source_chat_ids") == q.get("source_chat_ids")
                groups = pair_targets(q.get("source_chat_ids"), idx)
                if not groups:
                    continue
                name = f"{scope}-{j}"
                for m, keys in predictions[name].items():
                    counts[m][name] = [
                        pair_hit(keys[:2], groups),
                        pair_hit(keys, groups),
                        int(bool(set(keys[:1]) & groups[1])),
                        directed([keys[:2]], groups) if len(keys) >= 2 else 0,
                    ]
    summary = []
    for m, data in counts.items():
        assert len(data) == 180
        base = counts[m[:4] + "baseline" if m.startswith("Flat") else "Jointbaseline"]
        for i, metric in enumerate(["both2", "both6", "newFirst", "newThenOld"]):
            summary.append(
                {
                    "method": m,
                    "metric": metric,
                    "hits": sum(v[i] for v in data.values()),
                    **paired({n: (base[n][i], v[i]) for n, v in data.items()}),
                }
            )
    save(out / "updates.csv", summary)


def reports(notes, out):
    scores = table(out / "scores.csv")
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    origin = {r["source"]: r["origin"] for r in csv_rows(out / "police/provenance.csv")}
    times = {r["id"]: int(r["received"]) for r in reports}
    gold = {
        r["id"]: r["origin"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    assert origin == gold
    stamps = {r["id"]: set(re.findall(r"\b\d{1,2}:\d\d\b", r["text"])) for r in reports}
    raw = []
    for stage, cuts in [
        ("arrival", sorted(set(times.values()))),
        ("final", [max(times.values())]),
    ] + [(f"later{n}", [n]) for n in (29, 30, 31)]:
        for m in (*MODES, "one"):
            hits = total = duplicate = contaminated = isolated = 0
            for cut in cuts:
                pool = [k for k, v in times.items() if v <= cut]
                age = {
                    k: scores[min(256, round(256 * (cut - times[k]) / 20))]
                    for k in pool
                }
                order = reorder(
                    pool,
                    lambda k, m=m, age=age: (
                        age[k]
                        if m == "globalAge" or (m == "targeted" and origin[k] != k)
                        else 1
                    ),
                )
                kept = (unique(order, origin) if m == "one" else order)[:8]
                hits += sum(gold[k] == k for k in kept)
                duplicate += len(kept) - len({gold[k] for k in kept})
                total += len(kept)
                for i, k in enumerate(pool):
                    if stage == "arrival" and times[k] != cut:
                        continue
                    context = pool[max(0, i - 1) : i + 1]
                    for cross in (False, True):
                        combined = {
                            t
                            for key in context
                            if cross or key == k
                            for t in stamps[key]
                        }
                        if combined - stamps[k]:
                            if cross:
                                contaminated += 1
                            else:
                                isolated += 1
            raw.append(
                {
                    "stage": stage,
                    "policy": m,
                    "slots": total,
                    "direct": hits,
                    "repeated_origins": duplicate,
                    "foreign_clock_if_joined": contaminated,
                    "foreign_clock_separate": isolated,
                }
            )
    save(out / "reports.csv", raw)


if __name__ == "__main__":
    s, notes, lit, out = map(Path, sys.argv[1:])
    verify(notes, out, "answers-seal.csv", "episode-context")
    decisions, predictions = load(out / "rankings.json")
    calendar(s, lit, out, decisions)
    updates(s, out, predictions)
    reports(notes, out)
