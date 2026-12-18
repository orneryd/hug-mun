"""Count calendar cues in pinned BEAM prompts and separately in annotations."""

import ast
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clock_dates import STAMP, civil, dates
from measure import files, group_sources, unpack
from semantic_time import window


def check_sources(counter, item, days, turns):
    groups = group_sources(item, turns)
    if not groups or not all(groups) or any(len(ids) != 1 for g in groups for ids in g):
        counter["unresolved_ids"] += 1
        return
    positions = {int(ids[0][1:]) - 1 for g in groups for ids in g}
    texts = [turns[i]["content"] for i in positions]
    parsed = {d for t in texts for _, _, d in dates(t) if d}
    literal = set()
    for t in texts:
        for m in STAMP.finditer(t):
            try:
                literal.add(civil(m[0]))
            except ValueError:
                continue
    counter["parsed_all"] += int(days <= parsed)
    counter["literal_all"] += int(days <= literal)
    counter["literal_some"] += int(bool(days & literal) and not days <= literal)
    counter["literal_none"] += int(not days & literal)


def census(root):
    counts = defaultdict(Counter)
    seen = set()
    for split, path in files(root / "100K/data.parquet", root, root / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            columns=["conversation_id", "probing_questions", "chat"], batch_size=1
        ):
            row = batch.to_pylist()[0]
            key = (split, row["conversation_id"])
            assert key not in seen
            seen.add(key)
            turns = list(unpack(row["chat"]))
            tasks = ast.literal_eval(row["probing_questions"])
            assert len(tasks) == 10
            for task, items in tasks.items():
                assert len(items) == 2
                for item in items:
                    counter = counts[task]
                    span = window(item["question"])
                    field = (
                        "neither"
                        if not span
                        else "single"
                        if span[0] == span[1]
                        else "range"
                    )
                    counter[field] += 1
                    if task == "temporal_reasoning":
                        counter["duration_labels"] += int(
                            item["temporal_type"]
                            in (
                                "duration_calculation",
                                "inferential_duration_calculation",
                            )
                        )
                        points = item["time_points"]
                        assert isinstance(points, list) and all(
                            isinstance(t, str) for t in points
                        )
                        days = {d for point in points for _, _, d in dates(point) if d}
                        if len(days) >= 2:
                            counter["two_in_annotations"] += 1
                            counter["two_with_neither"] += int(not span)
                            check_sources(counter, item, days, turns)
    assert len(seen) == 100 and len(counts) == 10
    return counts


if __name__ == "__main__":
    rows = census(Path(sys.argv[1]))
    out = csv.writer(sys.stdout, lineterminator="\n")
    cols = (
        "single",
        "range",
        "neither",
        "two_in_annotations",
        "two_with_neither",
        "duration_labels",
        "unresolved_ids",
        "parsed_all",
        "literal_all",
        "literal_some",
        "literal_none",
    )
    out.writerow(["task", *cols])
    for task, counts in sorted(rows.items()):
        assert sum(counts[k] for k in cols[:3]) == 200
        out.writerow(
            [
                task,
                *(
                    counts[k] if k in cols[:3] or task == "temporal_reasoning" else ""
                    for k in cols
                ),
            ]
        )
