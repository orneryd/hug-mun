"""Only the source adapter knows how to traverse the published conversation containers."""

import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from prepare import files, unpack


def extract(src, dest):
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            messages = [
                [i, t["content"]]
                for i, t in enumerate(unpack(row["chat"]), 1)
                if t["role"] == "user"
            ]
            assert messages
            data = json.dumps(messages, ensure_ascii=False).encode()
            (dest / (key + ".json")).write_bytes(data)
            print(key, len(messages), hashlib.sha256(data).hexdigest(), flush=True)


def questions(base, dest):
    folders = sorted((base / "data").glob("*/blind.json"))
    assert len(folders) == 100
    for path in folders:
        texts = [r["question"] for r in json.loads(path.read_text())]
        assert len(texts) == 20
        (dest / (path.parent.name + ".json")).write_text(json.dumps(texts))


if __name__ == "__main__":
    {"inputs": extract, "questions": questions}[sys.argv[1]](*map(Path, sys.argv[2:]))
