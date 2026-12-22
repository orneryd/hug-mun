"""Separate export of unlabelled questions only. Scores run after capture."""
import ast
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq


def run(src, out):
    for batch in pq.ParquetFile(src / "100K/data.parquet").iter_batches(
            batch_size=1, columns=["conversation_id", "probing_questions"]):
        record, = batch.to_pylist()
        name = f"100K-{int(record['conversation_id']):02}"
        if name in {"100K-03", "100K-15"}:
            tasks = ast.literal_eval(record["probing_questions"])
            texts = [q["question"] for group in tasks.values() for q in group]
            assert len(texts) == 20
            (out / (name + ".questions")).write_text(json.dumps(texts) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
