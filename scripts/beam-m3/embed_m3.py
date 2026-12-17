"""Build one dense dataset per conversation from the baseline's searchable text."""

import ast
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from prepare import documents, files, pack, unpack

# The baseline prepends update-choice, which has its own audit.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))


def inputs(base):
    src = base / "sources"
    seen = set()
    for name, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{name}-{int(row['conversation_id']):02}"
            assert key not in seen
            seen.add(key)
            folder = base / "data" / key
            docs = documents(list(unpack(row["chat"])))
            assert len(docs) == int((folder / "ready").read_text())
            items = json.loads((folder / "blind.json").read_text())
            tasks = ast.literal_eval(row["probing_questions"])
            qs = [q["question"] for group in tasks.values() for q in group]
            assert qs == [item["question"] for item in items] and len(qs) == 20
            assert all(pack(docs, i["ranks"]) == i["evidence"] for i in items)
            yield key, docs, qs
    assert len(seen) == 100


def texts(docs, qs):
    return [
        (s[:2200] + " " + a[:240]).strip() or "empty" for _, _, s, a in docs.values()
    ] + qs


def fingerprint(docs, strings):
    return hashlib.sha256(
        json.dumps([list(docs), strings], ensure_ascii=False).encode()
    ).hexdigest()


def check(a, n):
    assert a.shape == (n, 1024) and np.isfinite(a).all()
    assert np.max(np.abs(np.linalg.norm(a, axis=1) - 1)) < 0.0001


def vectorize(client, batch):
    for attempt in range(5):
        try:
            r = client.post(
                os.environ["BGE_URL"], json={"model": "bge-m3", "input": batch}
            )
            if r.status_code in (400, 413, 500) and len(batch) > 1:
                half = len(batch) // 2
                print("split", r.status_code, len(batch), flush=True)
                return np.vstack(
                    [vectorize(client, batch[:half]), vectorize(client, batch[half:])]
                )
            r.raise_for_status()
            body = r.json()
            assert body["model"] == "bge-m3"
            rows = sorted(body["data"], key=lambda v: v["index"])
            assert [v["index"] for v in rows] == list(range(len(batch)))
            a = np.asarray([v["embedding"] for v in rows], dtype=np.float32)
            check(a, len(batch))
            return a
        except httpx.HTTPError as exc:
            print("retry", type(exc).__name__, attempt, flush=True)
            if attempt == 4:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def batches(strings):
    start = size = 0
    for i, s in enumerate(strings):
        if i > start and (i - start >= 64 or size + len(s) > 16500):
            yield strings[start:i]
            start, size = i, 0
        size += len(s)
    if start < len(strings):
        yield strings[start:]


def main(base, root):
    with (
        httpx.Client(timeout=120, trust_env=False) as client,
        ThreadPoolExecutor(max_workers=3) as pool,
    ):
        for key, docs, qs in inputs(base):
            dest = root / "cache" / (key + ".npz")
            strings = texts(docs, qs)
            digest = fingerprint(docs, strings)
            if dest.exists():
                with np.load(dest) as saved:
                    assert saved["digest"].item() == digest
                    check(saved["a"], len(strings))
                continue
            start = time.monotonic()
            pieces = []
            for j, a in enumerate(
                pool.map(lambda b: vectorize(client, b), batches(strings))
            ):
                pieces.append(a)
                if j % 50 == 0:
                    print(
                        "progress",
                        key,
                        j,
                        sum(map(len, pieces)),
                        round(time.monotonic() - start, 1),
                        flush=True,
                    )
            a = np.vstack(pieces)
            check(a, len(strings))
            dots = np.sum(vectorize(client, [strings[0]]) * a[:1], axis=1)
            assert dots[0] > 0.999
            with dest.with_suffix(".tmp").open("wb") as f:
                np.savez(f, a=a, digest=digest, cosine=dots[0])
            dest.with_suffix(".tmp").replace(dest)
            print(
                "saved",
                key,
                len(a),
                round(time.monotonic() - start, 1),
                float(dots[0]),
                flush=True,
            )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
