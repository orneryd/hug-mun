"""Evaluation side only. Convert Parquet source IDs to original turn positions.
The Go retrieval tests never call this converter or load its output.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq


def messages(x):
    if isinstance(x, list):
        for v in x:
            yield from messages(v)
    elif isinstance(x, dict):
        if "content" in x and "role" in x:
            yield x
        elif "turns" in x:
            yield from messages(x["turns"])
        else:
            for k, v in x.items():
                if k.startswith("plan-") and v:
                    yield from messages(v)


def main(root, out):
    out.mkdir()
    for path in sorted((root / "beam-full-2026-12-17/sources").glob("*/*.parquet")):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            (data,) = batch.to_pylist()
            scope = f"{path.parent.name}-{int(data['conversation_id']):02}"
            original = ast.literal_eval(data["probing_questions"])
            corrected = json.loads(
                (root / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            turns = [
                [str(t["id"]), t["role"][0] + str(i), hashlib.sha256(t["content"].encode()).hexdigest()]
                for i, t in enumerate(messages(data["chat"]), 1)
            ]
            rows = []
            for cat, qs in original.items():
                for q, other in zip(qs, corrected[cat], strict=True):
                    assert q["question"] == other["question"]
                    assert q.get("source_chat_ids") == other.get("source_chat_ids")
                    rows.append([cat, q["question"], q.get("source_chat_ids")])
            assert len(rows) == 20 and turns
            with (out / (scope + ".json")).open("x") as f:
                json.dump({"turns": turns, "questions": rows}, f)
    assert len(list(out.glob("*.json"))) == 100


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
