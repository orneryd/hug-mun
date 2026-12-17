"""Freeze text-free channel hits and reranker order from a paired retrieval run."""
import json
import math
from pathlib import Path
import sys

from pools import pools

CHANNELS = ["porter-hybrid", "porter-keyword", "vector"]


def rerank(jobs, model_dir, scores):
    import numpy as np
    import onnxruntime as rt
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=256)
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = 3
    opts.inter_op_num_threads = 1
    model = rt.InferenceSession(str(model_dir / "model.onnx"), sess_options=opts,
                                providers=["CPUExecutionProvider"])
    jobs.sort(key=lambda job: len(job[2]) + len(job[3]))
    for start in range(0, len(jobs), 24):
        batch = jobs[start:start+24]
        tokens = tok.encode_batch([(q, text) for _, _, q, text in batch])
        inputs = {k: np.array([getattr(t, attr) for t in tokens], dtype=np.int64)
                  for k, attr in [('input_ids', 'ids'), ('attention_mask', 'attention_mask'),
                                  ('token_type_ids', 'type_ids')]}
        values = model.run(None, inputs)[0].reshape(-1)
        for (i, key, _, _), value in zip(batch, values, strict=True):
            assert math.isfinite(value)
            scores[i][key] = float(value)
        if start % 480 == 0:
            print(start, len(jobs), flush=True)


def load(path):
    return json.loads(path.read_text())


def freeze(work, previous, model_dir, dest):
    data = load(previous / "input.json")
    sections = load(previous / "sections.json")
    cache = load(previous / "logits.json")
    results = load(work / "rankings.json")
    assert len(results) == 770 and len(data["queries"]) == len(cache) == 70
    timings = {}
    for line in (work / "search.log").read_text().splitlines():
        if line.startswith("search_ns "):
            _, i, key, ns = line.split()
            assert (int(i), key) not in timings
            timings[int(i), key] = int(ns)
    jobs, scores, records, keys = [], [], [], []
    for i, q in enumerate(data["queries"]):
        parts = sections[q["conv"]]
        ids = sum(parts, [])
        idx = {k: p for p, k in enumerate(ids)}
        keys.append(ids)
        order = list(range(11*i, 11*i+11))
        if i % 2:
            order.insert(0, order.pop())
        raw, ns = [], []
        for j, row in enumerate(order):
            names = [f"{c}-{4 if j else 40}" for c in CHANNELS]
            assert set(results[row]) == set(names)
            raw.append([[idx[k] for k in results[row][name]] for name in names])
            ns.append(sum(timings.pop((row, name)) for name in names))
        _, matched = pools(raw, list(map(len, parts)), i)
        scores.append({})
        for p in sorted(set(matched[0]) | set(matched[1])):
            key = ids[p]
            if key in cache[i]["0"]:
                scores[i][key] = cache[i]["0"][key]
            else:
                jobs.append((i, key, q["question"], data["turns"][key]["text"]))
        records.append(dict(raw=raw, ns=ns, cached=len(scores[i])))
    assert not timings
    rerank(jobs, model_dir, scores)
    for r, values, ids in zip(records, scores, keys, strict=True):
        index = {k: p for p, k in enumerate(ids)}
        r["order"] = [index[k] for k in sorted(values, key=lambda k: (-values[k], k))]
    (work / "scores.json").write_text(json.dumps(scores))
    dest.write_text(json.dumps(records, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
