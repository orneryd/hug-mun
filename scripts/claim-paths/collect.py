"""Construct candidate claim links within the fixed baseline pools."""

import json
import sys
import time
from pathlib import Path

import numpy as np
from discover import graph, keywords, matrix, save, sha
from linkage import candidates, early, features, fields, reserve
from source_text import pools


def parsed(src, scope, keys, wait):
    result = {}
    for name in keys:
        line = src.readline()
        deadline = time.monotonic() + 180
        while not line.endswith("\n") and wait and time.monotonic() < deadline:
            time.sleep(1)
            line += src.readline()
        key, k, rows = json.loads(line)
        assert key == scope and k == name
        result[k] = fields(rows)
    return result


def build(s, notes, old, lab, arm, wait):
    out = lab / arm
    folder = out / "rank"
    folder.mkdir(parents=True)
    seals = []
    with graph(lab) as db, (lab / "parsed.jsonl").open() as src:
        for scope, docs, blind, ranks in pools(s, notes, old):
            keys = sorted({k for r in ranks for k in r["pool"]})
            parts = parsed(
                src, scope, keys + ["q" + str(i) for i in range(len(blind))], wait
            )
            words = {k: features(v) for k, v in parts.items()}
            raw = {k: keywords(docs[k][2]) for k in keys}
            with np.load(matrix(s, scope)) as f:
                a = f["a"]
            vectors = {k: a[i] for i, k in enumerate(docs) if k in parts}
            turns = {k: docs[k][0] for k in keys}
            reports = {
                k: {
                    "ID": k,
                    "Text": docs[k][2][:2200],
                    "Turn": turns[k],
                    "Vector": vectors[k].tolist(),
                }
                for k in keys
            }
            cache = {}
            rows = []
            for i, (r, q) in enumerate(zip(ranks, blind, strict=True)):
                query = a[len(docs) + i]
                params = (
                    r["pool"],
                    turns,
                    vectors,
                    query,
                    parts,
                    words,
                    words["q" + str(i)],
                    len(r["links"]),
                    cache,
                    raw,
                )
                links, control, focused, alternate, offsets = candidates(*params)
                if arm == "reserved":
                    links, control, offsets = reserve(
                        r["pool"], turns, cache, r["links"]
                    )
                if arm in ("early", "rrf"):
                    links, control, offsets = early(
                        r["pool"],
                        turns,
                        cache,
                        r["seed"],
                        r["Flat"],
                        params[6],
                        words,
                        vectors,
                        query,
                        arm == "rrf",
                    )
                spans = {
                    (a, b): pair for (a, b), pair in zip(links, offsets, strict=True)
                }
                if arm == "focused":
                    links, control = focused, alternate
                req = {
                    "Query": q["question"],
                    "Vector": query.tolist(),
                    "Reports": [reports[k] for k in r["pool"]],
                    "Cut": docs[next(reversed(docs))][0],
                    "Links": links,
                    "Adjacent": control,
                }
                got = db(req)
                assert got["Flat"] == r["Flat"], scope
                rows.append(
                    {
                        "seed": r["seed"],
                        "links": links,
                        "pool": r["pool"],
                        "adjacent": control,
                        "supports": [spans[a, b] for a, b in links],
                        **got,
                    }
                )
            path = folder / (scope + ".json")
            path.write_text(json.dumps(rows, separators=(",", ":")))
            seals.append({"scope": scope, "sha256": sha(path)})
            print(scope, flush=True)
    assert len(seals) == 100
    save(out / "seal.csv", seals)


if __name__ == "__main__":
    assert sys.argv[5] in ("primary", "focused", "reserved", "early", "rrf")
    build(*map(Path, sys.argv[1:5]), sys.argv[5], sys.argv[6:] == ["wait"])
