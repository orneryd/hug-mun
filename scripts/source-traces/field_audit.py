"""Post-lock attribution and shortlist diagnostics."""

import ast
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from dual_pack import sources
from identity_slots_dates import verify
from measure import files, save, unpack
from prior_score import pair_hit, pair_targets
from reader import load


def focused(notes, out):
    verify(notes, out, "focus-seal.csv", "source-traces")
    masked = load(out / "masked.json")
    cases = load(out / "cases.json")
    truth = {
        r["id"]: r["origin"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    result = defaultdict(Counter)
    origins = []
    for r in csv_rows(out / "focused.csv"):
        scope, kind, target = cases.pop(r["id"])
        chosen = r["guarded"] or None
        value = "constructed"
        if kind == "fiction":
            value = "fixture"
            cut = next(t for k, t, _ in masked if k == scope)
            previous = [k for k, t, _ in masked if t < cut]
            selected = previous[ord(chosen) - 65] if chosen else None
            kind = "relay" if truth[scope] != scope else "other"
            target = truth[scope] if kind == "relay" else None
            chosen = selected
            origins.append(
                {
                    "source": scope,
                    "parent": chosen or "",
                    "role": r["role"],
                    "preserve": r["own"],
                }
            )
        for tag in (kind, "all"):
            counts = result[value, tag]
            counts["cases"] += 1
            counts["required"] += int(target is not None)
            counts["correct"] += int(bool(chosen) and chosen == target)
            counts["wrong"] += int(bool(chosen) and chosen != target)
            counts["missed"] += int(bool(target) and not chosen)
            counts["paths"] += int(r["paths"])
            counts["guided"] += int(bool(r["guided"]))
    assert not cases
    save(
        out / "scoped-controls.csv",
        [
            {"group": s, "case": k, **counts}
            for (s, k), counts in sorted(result.items())
        ],
    )
    save(out / "masked-links.csv", sorted(origins, key=lambda r: r["source"]))


def native(s, notes, out):
    counts = []
    choices = {}
    for mode, path, study in [
        ("raw", out, "source-traces"),
        ("scoped", out / "focused", "source-traces/focused"),
    ]:
        verify(notes, path, "seal.csv", study)
        verify(notes, path, "index-seal.csv", study)
        choices[mode] = load(path / "shortlist.json")
        tally = Counter()
        for file in sorted((path / "index").glob("*.json")):
            obj = load(file)
            tally.update(obj["roles"])
            for r in obj["records"]:
                tally["eligible_sources"] += 1
                tally["paths"] += r["paths"]
                tally["truncated"] += int(r["eligible"] > 18)
                for m in ("guided", "flat", "guarded", "check", "flatChecked"):
                    tally[m] += int(bool(r[m]))
        counts.extend(
            {"version": mode, "measure": k, "count": v}
            for k, v in sorted(tally.items())
        )
    save(out / "native.csv", counts)
    stats = defaultdict(Counter)
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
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
                name = f"{scope}-{i}"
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
                for mode, data in choices.items():
                    methods = data.pop(name)
                    for m, items in methods.items():
                        assert len(items) == len(set(items)) == 8
                        row = stats[mode, m]
                        row["questions"] += 1
                        row["changed"] += int(items != methods["prior"])
                        if status == "valid":
                            row["mapped"] += 1
                            row["complete"] += int(refs <= set(items))
                            row["found"] += len(refs & set(items))
                            row["total"] += len(refs)
                        if groups:
                            row["updates"] += 1
                            row["both"] += pair_hit(items, groups)
    assert all(not data for data in choices.values())
    save(
        out / "shortlist.csv",
        [{"version": v, "method": m, **r} for (v, m), r in sorted(stats.items())],
    )


if __name__ == "__main__":
    s, notes, out = map(Path, sys.argv[1:])
    focused(notes, out)
    native(s, notes, out)
