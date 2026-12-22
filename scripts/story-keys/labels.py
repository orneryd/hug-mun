"""Standalone original BEAM labels. Run outside the database process."""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

from export import HASHES, walk


def run(src, out):
    out.mkdir()
    for key in HASHES:
        for batch in pq.ParquetFile(src / key).iter_batches(
                batch_size=1, columns=["conversation_id", "chat", "probing_questions"]):
            obj, = batch.to_pylist()
            name = f"{key.split('/')[0]}-{int(obj['conversation_id']):02}"
            addresses = [
                [str(m["id"]), m["role"][0] + str(i), hashlib.sha256(m["content"].encode()).hexdigest()]
                for i, (_, m) in enumerate(walk(obj["chat"], []), 1)
            ]
            questions = [[cat, q["question"], q.get("source_chat_ids")]
                         for cat, group in ast.literal_eval(obj["probing_questions"]).items()
                         for q in group]
            assert len(questions) == 20
            with (out / (name + ".json")).open("x") as f:
                json.dump({"turns": addresses, "questions": questions}, f)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
