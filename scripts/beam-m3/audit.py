"""Post-retrieval source coverage audit. This module has no path to a paid worker."""

import ast
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from arms import cases, episodes, segment
from embed_m3 import check, files, fingerprint, texts, unpack
from hybrid import pack_cases
from paired import METHODS, save
from prepare import documents, pack

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ordering"))
from evaluate import targets
from score import score


def packed(item, docs):
    """Count only headers that actually reached the model, including partial excerpts."""
    hits = {
        k
        for k in item["ranks"]
        if f"[Turn {docs[k][0]} {docs[k][1]}] User:" in item["evidence"]
    }
    assert hits and hits == set(item["ranks"][: len(hits)])
    return hits


def group_sources(labels, turns):
    positions = defaultdict(list)
    for j, t in enumerate(turns, 1):
        if t["role"] == "user":
            positions[t["id"]].append(f"u{j}")
    raw = labels["source_chat_ids"]
    groups = raw.values() if isinstance(raw, dict) else raw
    return [
        [positions.get(k, []) for k in (g if isinstance(g, list) else [g])]
        for g in groups
    ]


def diagnostic(cat, q, turns, ids):
    if cat == "knowledge_update":
        status, matches, overlap = targets(
            q, turns, [("x", int(k[1:]), "") for k in ids]
        )
        if status == "valid" and overlap:
            status = "overlap"
        return status, 1, int(bool(matches)), int(bool(matches))
    groups = group_sources(q, turns)
    assert groups and all(groups)
    ambiguous = any(len(opts) > 1 for group in groups for opts in group)
    missing = any(not any(group) for group in groups)
    strict = score(groups, ids, True)
    loose = score(groups, ids, False)
    return (
        "missing" if missing else "ambiguous" if ambiguous else "valid",
        len(groups),
        strict[0],
        loose[0],
    )


def read(path):
    return json.loads(path.read_text())


def audit(base, root, output):
    src = base / "sources"
    meta = []
    cover = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for b in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = b.to_pylist()[0]
            cid = int(row["conversation_id"])
            key = f"{split}-{cid:02}"
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            tasks = ast.literal_eval(row["probing_questions"])
            labels = [
                (cat, n, q)
                for cat, group in tasks.items()
                for n, q in enumerate(group, 1)
            ]
            qs = [q["question"] for _, _, q in labels]
            assert len(qs) == 20
            cache = root / "cache" / (key + ".npz")
            with np.load(cache) as z:
                a = z["a"]
                check(a, len(docs) + 20)
                assert z["digest"].item() == fingerprint(docs, texts(docs, qs))
                cosine = float(z["cosine"])
                assert cosine > 0.999
            folder = root / "data" / key
            ranges, links = episodes(list(docs), a[: len(docs)])
            records = {k: segment(v) for k, v in docs.items()}
            assert read(folder / "episodes.json") == json.loads(
                json.dumps({"ranges": ranges, "records": records})
            )
            ranks = read(folder / "rankings.json")
            variants = cases(docs, records, links, ranks, qs)
            variants["hybrid"] = pack_cases(docs, qs, ranks)
            orig = read(base / "data" / key / "blind.json")
            variants["keyword"] = [
                {
                    "question": q,
                    "ranks": item["ranks"],
                    "evidence": pack(docs, item["ranks"]),
                }
                for q, item in zip(qs, orig, strict=True)
            ]
            for method in METHODS:
                source = (
                    {"keyword": base, "hybrid": root}.get(method, root / method)
                    / "data"
                    / key
                )
                assert read(source / "blind.json") == variants[method]
                assert (source / "rubrics.json").read_bytes() == (
                    base / "data" / key / "rubrics.json"
                ).read_bytes()
                for item, (cat, n, q) in zip(variants[method], labels, strict=True):
                    if cat not in ("event_ordering", "knowledge_update"):
                        continue
                    selected = packed(item, docs)
                    status, groups, low, high = diagnostic(cat, q, turns, selected)
                    ranked = diagnostic(cat, q, turns, set(item["ranks"]))
                    assert (
                        low <= high <= groups and low <= ranked[2] and high <= ranked[3]
                    )
                    cover.append(
                        {
                            "split": split,
                            "conversation": cid,
                            "category": cat,
                            "question": n,
                            "method": method,
                            "status": status,
                            "groups": groups,
                            "ranked": len(item["ranks"]),
                            "packed": len(selected),
                            "ranked_low": ranked[2],
                            "ranked_high": ranked[3],
                            "packed_low": low,
                            "packed_high": high,
                        }
                    )
            meta.append(
                {
                    "split": split,
                    "conversation": cid,
                    "turns": len(docs),
                    "episodes": len(ranges),
                    "fragments": sum(len(t["parts"]) for t in records.values()),
                    "single_cosine": cosine,
                    "identical_keyword_lists": sum(
                        k["porter-keyword-24"] == old["ranks"]
                        for k, old in zip(ranks, orig, strict=True)
                    ),
                    "same_keyword_sets": sum(
                        set(k["porter-keyword-24"]) == set(old["ranks"])
                        for k, old in zip(ranks, orig, strict=True)
                    ),
                    "vectors_sha256": hashlib.sha256(a.tobytes()).hexdigest(),
                    "ranks_sha256": hashlib.sha256(
                        (folder / "rankings.json").read_bytes()
                    ).hexdigest(),
                }
            )
            print(key, meta[-1]["identical_keyword_lists"], flush=True)
    assert len(meta) == 100 and len(cover) == 2000
    save(output / "datasets.csv", meta)
    save(output / "coverage.csv", cover)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    audit(*map(Path, sys.argv[1:]))
