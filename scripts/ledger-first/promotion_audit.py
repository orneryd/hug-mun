"""Trace individual cited groups after freezing all evidence packets."""

import ast
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows
from measure import files, group_sources, save, unpack
from promotion_read import ARMS, inputs, retrieve
from reader import digest, load


def audit(work, root, dual, chain, alias, prior, frames, oc, beam, out):
    original = "Hybrid_mentions"
    methods = (original, "same_mentions", *ARMS)
    records = {
        (r["key"], int(r["index"]), r["arm"]): r
        for r in csv_rows(work / "coverage.csv")
        if r["arm"] in methods
    }
    old_losses = {
        (r["scope"], int(r["index"]), int(r["group"]))
        for r in csv_rows(NOTES / "resolve" / "loss.csv")
    }
    src = beam / "sources"
    counts = {arm: Counter() for arm in methods}
    changes = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            key = f"{split}-{int(doc['conversation_id']):02}"
            data = inputs(key, root, work, dual, chain, alias, prior, frames, oc)
            turns = list(unpack(doc["chat"]))
            labels = [
                q
                for bucket in ast.literal_eval(doc["probing_questions"]).values()
                for q in bucket
            ]
            rankings = load(root / "runs" / key / "result.json")
            questions = load(root / "questions" / (key + ".json"))
            for i, q in enumerate(questions):
                if (key, i, original) not in records:
                    continue
                paths, arms = retrieve(data, rankings[i]["96"], q)
                hits = {}
                for arm in methods:
                    rec = records.pop((key, i, arm))
                    body, pos, _, _ = fit(paths, arms[arm], len, LIMIT)
                    assert digest(body) == rec["evidence_sha"]
                    selected = set(pos) - set(arms[arm][0])
                    counts[arm].update(
                        packets=1,
                        chars=len(body),
                        expanded=len(selected),
                        recurring=len(selected & data[1]),
                    )
                    if rec["task"] != "event_ordering" or rec["status"] != "valid":
                        continue
                    sources = {f"u{paths[p]['Turn']}" for p in pos}
                    hits[arm] = {
                        j
                        for j, g in enumerate(group_sources(labels[i], turns))
                        if any(t in sources for items in g for t in items)
                    }
                    assert len(hits[arm]) == int(rec["hit"])
                if not hits:
                    continue
                for arm in methods:
                    for j in sorted(hits[arm] ^ hits[original]):
                        changes.append(
                            {
                                "scope": key,
                                "index": i,
                                "group": j,
                                "arm": arm,
                                "change": 1 if j in hits[arm] else -1,
                            }
                        )
                for j in hits["layered"] - hits["same_mentions"]:
                    old_losses.discard((key, i, j))
            print(key, flush=True)
    assert not records
    print("Prior lost groups still missing", len(old_losses))
    save(out / "groups.csv", changes)
    save(out / "usage.csv", [{"arm": k, **v} for k, v in counts.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
