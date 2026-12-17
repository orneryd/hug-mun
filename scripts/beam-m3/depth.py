"""Exploratory exact dense candidate coverage. Does not generate or grade answers."""

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from audit import group_sources
from embed_m3 import check, files, fingerprint, texts, unpack
from paired import save
from prepare import documents
from score import score


def disjoint(groups):
    """A constructive lower bound on turns needed, allowing any occurrence of a cited ID."""
    seen = set()
    count = 0
    candidates = [{k for opts in group for k in opts} for group in groups]
    for possible in sorted(candidates, key=len):
        if possible and seen.isdisjoint(possible):
            seen.update(possible)
            count += 1
    return count


def probe(base, root, out):
    src = base / "sources"
    rows = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            cid = int(row["conversation_id"])
            key = f"{split}-{cid:02}"
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            ids = list(docs)
            labels = [
                (tag, n, q)
                for tag, items in ast.literal_eval(row["probing_questions"]).items()
                for n, q in enumerate(items, 1)
            ]
            with np.load(root / "cache" / (key + ".npz")) as z:
                a = z["a"]
                check(a, len(docs) + 20)
                assert z["digest"].item() == fingerprint(
                    docs, texts(docs, [q["question"] for _, _, q in labels])
                )
            ranks = json.loads((root / "data" / key / "rankings.json").read_text())
            for i, (tag, n, q) in enumerate(labels):
                if tag != "event_ordering":
                    continue
                # Unit-length float32 dot products. Break ties by earlier turn.
                sims = np.einsum("ij,j->i", a[: len(ids)], a[len(ids) + i])
                ordered = [ids[j] for j in np.argsort(-sims, kind="stable")]
                groups = group_sources(q, turns)
                r = {
                    "split": split,
                    "conversation": cid,
                    "question": n,
                    "documents": len(docs),
                    "groups": len(groups),
                    "disjoint_bound": disjoint(groups),
                    "common_at_24": len(set(ordered[:24]) & set(ranks[i]["vector-24"])),
                }
                for depth in (24, 48, 96, 192, 384, None):
                    name = str(depth) if depth is not None else "all"
                    selected = set(ordered[:depth])
                    r["low_" + name] = score(groups, selected, True)[0]
                    r["high_" + name] = score(groups, selected, False)[0]
                rows.append(r)
    assert len(rows) == 200
    save(out, rows)


if __name__ == "__main__":
    probe(*map(Path, sys.argv[1:]))
