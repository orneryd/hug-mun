"""A separate artificial write-back stress test. Only origin IDs establish copies."""

import ast
import json
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from dual_pack import sources
from identity_slots_dates import verify
from measure import files, save, sha, unpack
from packet import bank_for, checks, ranks
from prior_score import pair_hit, pair_targets
from reader import load

from clock_trial import reorder
from episodes import table


def unique(items, origins):
    seen = set()
    result = []
    for k in items:
        origin = origins[k]
        if origin in seen:
            continue
        result.append(k)
        seen.add(origin)
    return result


def stress(order, ages):
    originals = [(k, 0) for k in order]
    extra = [(k, i + 1) for i, k in enumerate(order[:1] * 2 + order[1:2])]
    noisy = originals[:2] + extra + originals[2:]
    origins = {t: t[0] for t in noisy}
    cases = {
        "clean": originals,
        "echo": noisy,
        "all": reorder(noisy, lambda t: ages[t[0]]),
        "copies": reorder(noisy, lambda t: ages[t[0]] if t[1] else 1),
        "one": unique(noisy, origins),
    }
    assert cases["one"] == originals
    return {name: [k for k, _ in items[:8]] for name, items in cases.items()}


def lock(s, notes, out):
    verify(notes, out, "seal.csv", "episode-context")
    tab = table(out / "scores.csv")
    graphs, _ = checks(notes)
    predictions = {}
    for rec in csv_rows(notes / "find-prior/seal.csv"):
        scope = rec["scope"]
        path = s / "find-prior-v1/rank" / (scope + ".json")
        assert sha(path) == rec["sha256"]
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        age = {
            k: tab[round(256 * (len(bank) - i - 1) / max(1, len(bank) - 1))]
            for i, k in enumerate(bank)
        }
        for i, row in enumerate(load(path), 1):
            predictions[f"{scope}-{i}"] = {
                m: stress(ranks(row, m), age) for m in ("Flat", "Joint")
            }
    assert len(predictions) == 2000
    file = out / "echo.json"
    file.write_text(json.dumps(predictions, separators=(",", ":")))
    save(out / "echo-seal.csv", [{"file": file.name, "sha256": sha(file)}])


def grade(s, notes, out):
    verify(notes, out, "echo-seal.csv", "episode-context")
    predictions = load(out / "echo.json")
    src = s / "beam-full-2026-12-17/sources"
    totals = defaultdict(lambda: defaultdict(int))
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
            for i, (cat, q) in enumerate(tasks, 1):
                labels = q.get("source_chat_ids")
                assert any(
                    x["question"] == q["question"]
                    and x.get("source_chat_ids") == labels
                    for x in alt[cat]
                )
                status, refs = sources(labels, idx)
                groups = (
                    pair_targets(labels, idx) if cat == "knowledge_update" else None
                )
                for m, methods in predictions.pop(f"{scope}-{i}").items():
                    for name, items in methods.items():
                        row = totals[m, name]
                        row["questions"] += 1
                        row["distinct"] += len(set(items))
                        row["slots"] += len(items)
                        if status == "valid":
                            row["mapped"] += 1
                            row["complete"] += int(refs <= set(items))
                            row["found"] += len(refs & set(items))
                            row["total"] += len(refs)
                        if groups:
                            row["updates"] += 1
                            row["both"] += pair_hit(items, groups)
    assert not predictions
    save(
        out / "echo.csv",
        [{"method": m, "case": case, **v} for (m, case), v in totals.items()],
    )


if __name__ == "__main__":
    {"lock": lock, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
