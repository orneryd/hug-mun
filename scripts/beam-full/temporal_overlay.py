"""Build a separate local copy of BEAM question metadata with reviewed date fixes."""

import ast
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq
from prepare import files, unpack

# One-based within temporal_reasoning. Guard the whole original record, not just its ID.
FIXES = {
    ("100K-01", 1): (
        "acf56866856f4c8a4966631f674e63dc9f75117bf691a3852223325a0e9b2d98",
        "2024-01-15",
        "2024-03-15",
        "8 weeks and 4 days",
        "Jan 15, 2024",
        "March 15, 2024",
    ),
    ("1M-18", 2): (
        "19eb4078037218287e6bef5170204c45af335964a06b54bd4effa2eaa7f2de9a",
        "2024-02-28",
        "2024-04-15",
        "47 days",
        "February 28, 2024",
        "April 15, 2024",
    ),
    ("10M-03", 2): (
        "064d29dceddbbf815e56ee5bf53ff404cc8908f297ff27e782ae7535d6a86630",
        "2025-01-21",
        "2025-02-01",
        "11 days",
        "2025-01-21",
        "2025-02-01",
    ),
}


def correct(key, q, turns):
    digest, start, end, label, first, last = FIXES[key]
    if hashlib.sha256(json.dumps(q, sort_keys=True).encode()).hexdigest() != digest:
        raise ValueError(f"unexpected question version {key}")
    for event, token in (("first_event", first), ("second_event", last)):
        ids = q["source_chat_ids"][event]
        matches = [
            t["content"] for t in turns if t["role"] == "user" and t["id"] in ids
        ]
        if len(matches) != 1 or token not in matches[0]:
            raise ValueError(f"missing or ambiguous source {key} {event}")
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    weeks, extra = divmod(days, 7)
    expected = f"{weeks} weeks and {extra} days" if "weeks" in label else f"{days} days"
    if label != expected:
        raise ValueError(f"elapsed duration mismatch {key}")
    changes = {"rubric": [f"LLM response should state: {label}", q["rubric"][1]]}
    if key != ("10M-03", 2):
        changes.update(
            answer=f"The elapsed time from {start} to {end} is {label}.",
            calculation_required=f"{end} - {start} = {days} days"
            + (f" = {label}" if "weeks" in label else ""),
        )
    return {**q, **changes}


def build(root, dest):
    if dest.exists():
        raise FileExistsError(dest)
    records = {}
    changed = set()
    for split, path in files(root / "100K/data.parquet", root, root / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "probing_questions", "chat"]
        ):
            row = batch.to_pylist()[0]
            name = f"{split}-{int(row['conversation_id']):02}"
            tasks = ast.literal_eval(row["probing_questions"])
            if (
                name in records
                or len(tasks) != 10
                or any(len(v) != 2 for v in tasks.values())
            ):
                raise ValueError(name)
            probes = tasks["temporal_reasoning"]
            for index, probe in enumerate(probes, 1):
                key = (name, index)
                if key in FIXES:
                    probes[index - 1] = correct(key, probe, list(unpack(row["chat"])))
                    changed.add(key)
            records[name] = tasks
    if changed != FIXES.keys() or len(records) != 100:
        raise ValueError("incomplete dataset")
    dest.mkdir(parents=True, mode=0o700)
    for name, tasks in records.items():
        folder = dest / name
        folder.mkdir()
        (folder / "rubrics.json").write_text(json.dumps(tasks))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
