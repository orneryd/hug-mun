"""Build separate, row-aligned dense datasets from the local ordering study."""

import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
from tokenizers import Tokenizer

root = Path.cwd()
lab = root.parent


def load(path):
    return json.loads(path.read_text())


def rows(split):
    data = load(lab / "ordering" / split / "input.json")
    for key, v in data["turns"].items():
        if v["role"] == "user":
            yield key, v["conv"], v["text"]
    for i, q in enumerate(data["queries"]):
        yield f"q{i + 1}", q["conv"], q["question"]


def check(a, n, dim):
    assert a.shape == (n, dim) and np.isfinite(a).all()
    assert np.max(np.abs(np.linalg.norm(a, axis=1) - 1)) < 1e-4


def gpu(batch):
    body = json.dumps({"input": batch, "model": "bge-m3"}).encode()
    for attempt in range(4):
        try:
            req = Request(os.environ["BGE_URL"], body, {"Content-Type": "application/json"})
            with urlopen(req, timeout=90) as resp:
                reply = json.load(resp)
            items = sorted(reply["data"], key=lambda r: r["index"])
            assert [item["index"] for item in items] == list(range(len(batch)))
            return np.array([item["embedding"] for item in items], dtype="f")
        except OSError as exc:
            print(
                "retry", len(batch), attempt, type(exc).__name__, getattr(exc, "code", None), flush=True
            )
            if isinstance(exc, HTTPError) and exc.code in (400, 413, 500) and len(batch) > 1:
                k = len(batch) // 2
                return np.vstack((gpu(batch[:k]), gpu(batch[k:])))
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def cpu(model):
    import onnxruntime as rt

    path = root / "small" if model == "small" else lab / "repair"
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    sess = rt.InferenceSession(
        str(path / "model.onnx"), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    tok = Tokenizer.from_file(str(path / "tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=256)

    def embed(batch):
        tokens = tok.encode_batch(batch)
        ids = np.array([t.ids for t in tokens], dtype=np.int64)
        mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
        h = sess.run(
            None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        )[0]
        pooled = (
            h[:, 0]
            if model == "small"
            else (h * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1)[:, None]
        )
        return (pooled / np.linalg.norm(pooled, axis=1)[:, None]).astype("f")

    return embed


def encode(split, model):
    out = root / split
    out.mkdir(exist_ok=True)
    lines = list(rows(split))
    texts = [r[2] for r in lines]
    tok = Tokenizer.from_file(str(lab / "repair/tokenizer.json"))
    tok.no_padding()
    tok.no_truncation()
    tokens = tok.encode_batch(texts)
    cuts = [t.offsets[254][1] if len(t.ids) > 256 else len(s) for t, s in zip(tokens, texts)]
    prefixes = [s[:c] for s, c in zip(texts, cuts)]
    if model == "m3":
        with (out / "rows.jsonl").open("w") as f:
            for (key, scope, s), c in zip(lines, cuts):
                print(
                    json.dumps({"id": key, "scope": scope, "text": s, "cut": c}, ensure_ascii=False),
                    file=f,
                )
    dim = 1024 if model == "m3" else 384
    func = gpu if model == "m3" else cpu(model)
    jobs = list(enumerate(texts if model == "mini" else prefixes))
    if model == "m3":
        jobs.extend((i + len(lines), s) for i, s in enumerate(texts) if len(s) > cuts[i])
    jobs.sort(key=lambda r: len(r[1]))
    groups = []
    while jobs:
        k = min(64, max(1, 11500 // len(jobs[-1][1]))) if model == "m3" else 24
        groups.append(jobs[-k:])
        del jobs[-k:]
    a = np.zeros((len(lines), dim), dtype="f")
    extra = {}
    cache = out / (model + "-batches")
    cache.mkdir(exist_ok=True)

    def do(group):
        batch = [s for i, s in group]
        path = cache / (hashlib.sha256(json.dumps(group).encode()).hexdigest() + ".npy")
        if not path.exists():
            arr = func(batch)
            check(arr, len(batch), dim)
            np.save(path, arr)
        return np.load(path)

    with ThreadPoolExecutor(max_workers=3 if model == "m3" else 1) as pool:
        total = 0
        for j, (group, arr) in enumerate(zip(groups, pool.map(do, groups), strict=True)):
            for (i, _), vec in zip(group, arr, strict=True):
                if i < len(a):
                    a[i] = vec
                else:
                    extra[i - len(a)] = vec
            total += len(group)
            if j % 50 == 0:
                print(split, model, j, len(groups), total, flush=True)
    check(a, len(lines), dim)
    np.save(out / (model + ".npy"), a)
    if model == "m3":
        for i, v in extra.items():
            a[i] = v
        check(a, len(lines), dim)
        np.save(out / "full.npy", a)
    print("done", split, model, len(a), len(extra), flush=True)


if __name__ == "__main__":
    for split in ("500K", "1M"):
        encode(split, sys.argv[1])
