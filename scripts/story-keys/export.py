"""Serialize original conversations without question, plan, score or answer fields."""
import collections
import csv
import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

HASHES = {
    "100K/data.parquet": "c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace",
    "500K/data.parquet": "af05921c979355038e1761b7cde3d2dd713200dd3071b278de0200f6c7f30122",
    "1M/data.parquet": "41b5acbbb55a586b1305514ef9d9fb03365d9b3331b598a1c2dd7603d93ef533",
    "10M/10M-00000-of-00002.parquet": "31d96fd47ec56221d202e68792f26c00e49467dd4b36ee105c36ebd19ef78ad5",
    "10M/10M-00001-of-00002.parquet": "a4f13fe25af51d57405ae41008689c31d1421377f3efde56a024b441deb2ee65",
}


def walk(x, path):
    if isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, path + [i])
    elif isinstance(x, dict):
        if "content" in x and "role" in x:
            yield path, x
        elif "turns" in x:
            yield from walk(x["turns"], path + ["turns"])
        else:
            for k, v in x.items():
                if k.startswith("plan-") and v:
                    yield from walk(v, path + [k])


def run(src, police, out):
    out.mkdir(exist_ok=True)
    counts = collections.Counter()
    manifest = {}

    def write(name, rows):
        assert name not in manifest and rows
        path = out / (name + ".jsonl")
        with path.open("w") as f:
            for v in rows:
                v["scope"] = name
                v["sha256"] = hashlib.sha256(v["text"].encode()).hexdigest()
                print(json.dumps(v, ensure_ascii=False, separators=(",", ":")), file=f)
        manifest[name] = hashlib.sha256(path.read_bytes()).hexdigest()

    for key, sha in HASHES.items():
        with (src / key).open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == sha
        for batch in pq.ParquetFile(src / key).iter_batches(batch_size=1, columns=["conversation_id", "chat"]):
            obj, = batch.to_pylist()
            name = f"{key.split('/')[0]}-{int(obj['conversation_id']):02}"
            rows = []
            for tick, (path, m) in enumerate(walk(obj["chat"], []), 1):
                assert m["role"] in ("user", "assistant")
                rows.append(dict(key=m["role"][0] + str(tick), tick=tick, speaker=m["role"],
                                 path=path, original=m["id"], index=m.get("index"),
                                 anchor=m.get("time_anchor"), text=m["content"]))
            for field in ("original", "index", "anchor", "key"):
                freq = collections.Counter(r[field] for r in rows if r[field] not in ("", None))
                counts[field + "_missing"] += len(rows) - sum(freq.values())
                counts[field + "_nonunique_rows"] += sum(n for n in freq.values() if n > 1)
                counts[field + "_histories_with_duplicates"] += int(any(n > 1 for n in freq.values()))
            counts["messages"] += len(rows)
            write(name, rows)
    assert len(manifest) == 100
    with police.open() as f:
        write("fiction", [dict(key=m["id"], tick=int(m["received"]), speaker=m["source"],
                               text=m["text"]) for m in csv.DictReader(f)])
    for name, data in [("audit", counts), ("manifest", manifest)]:
        (out / (name + ".json")).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
