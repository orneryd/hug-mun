"""Order locked source receipts without accessing benchmark targets."""

import contextlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from selection import verified
from timeline_axes import keywords


def read(path):
    return json.loads(path.read_text())


@contextlib.contextmanager
def voter(out, weights):
    with subprocess.Popen(
        [out / "saga", weights, "pages"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:

        def query(raw):
            p.stdin.write(raw)
            p.stdin.flush()
            return json.loads(p.stdout.readline())

        try:
            yield query
        finally:
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError("ranker failed")


def run(x, b, y, out, models):
    dest = out / "orders"
    dest.mkdir(exist_ok=True)
    with (
        voter(out, models / "router-8.json") as int8,
        voter(out, models / "router-2.json") as ternary,
    ):
        for path in sorted((y / "trial/reads").glob("*.json")):
            filename = path.name
            target = dest / (path.stem + ".npz")
            if target.exists():
                continue
            features = read(y / "native/features" / filename)
            terms = {k: set(v) for k, v in features["terms"].items()}
            walks = read(x / "walks" / filename)
            pairs = verified(x, filename, walks)
            queries = read(x / "queries" / filename)["reads"]
            with np.load(b / "trial/order" / target.name) as base:
                keys = base["ids"].tolist()
                times = base["dynamic"]
            assert terms.keys() == set(keys)
            idx = {k: i for i, k in enumerate(keys)}
            result = {}
            operations = []
            for i, (q, walk, receipt, when) in enumerate(
                zip(queries, walks["reads"], read(path), times, strict=True)
            ):
                added = receipt["added"]
                scope = (
                    {k for k, j in zip(keys, when, strict=True) if j}
                    | set(added["activity"])
                    | set(added["near"])
                )
                ids = [k for k in keys if k in scope]
                assert len(ids) == len(scope)
                words = keywords(q["text"])
                req = {
                    "question": q["text"],
                    "ids": ids,
                    "query": sorted(words),
                    "base": q["base"],
                    "guided": walk["guided"],
                    "pairs": [(k, j) for k, j in pairs if k in scope and j in scope],
                    "terms": [sorted(terms[k] & words) for k in ids],
                    "lengths": [len(terms[k]) for k in ids],
                }
                raw = json.dumps(req, separators=(",", ":")).encode() + b"\n"
                a, t = int8(raw), ternary(raw)
                operations.append([a["op"], t["op"]])
                arms = a["orders"]
                arms["int8"] = arms.pop("adaptive")
                arms["ternary"] = t["orders"].pop("adaptive")
                assert all(arms[k] == v for k, v in t["orders"].items())
                positions = np.array([idx[k] for k in ids], dtype=np.int32)
                for name, order in arms.items():
                    assert sorted(order) == list(range(len(ids)))
                    result[f"{i}_{name}"] = positions[order]
            assert len(operations) == 20
            np.savez(target, operations=operations, **result)
            print(path.stem, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
