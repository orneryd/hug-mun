"""Independent BEAM-10M transfer. Input is a directory of the two original shards."""

import hashlib
import sys
from pathlib import Path

from run import run, select

HASHES = [
    "31d96fd47ec56221d202e68792f26c00e49467dd4b36ee105c36ebd19ef78ad5",
    "a4f13fe25af51d57405ae41008689c31d1421377f3efde56a024b441deb2ee65",
]


def shards(folder):
    for n, sha in enumerate(HASHES):
        path = folder / f"10M-{n:05}-of-00002.parquet"
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == sha
        yield path


def unpack(data):
    if isinstance(data, list):
        for item in data:
            yield from unpack(item)
    elif isinstance(data, dict):
        if "role" in data and "content" in data:
            yield data
        elif "turns" in data:
            yield from unpack(data["turns"])
        else:
            for field, plans in data.items():
                if field.startswith("plan-") and plans:
                    yield from unpack(plans)


def dataset(folder):
    import pyarrow.parquet as pq

    for path in shards(folder):
        for b in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["chat", "probing_questions"]
        ):
            row = b.to_pylist()[0]
            turns = list(unpack(row["chat"]))
            assert len(turns) > 0
            row["chat"] = [turns]
            yield row


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    run(folder, Path(sys.argv[2]), [select("10M", dataset(folder))])
