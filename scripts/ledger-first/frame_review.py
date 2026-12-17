"""Post hoc inspection of paired reader evidence, without rerunning the models."""

import ast
import sys
from pathlib import Path

import pyarrow.parquet as pq
from chain_audit import view
from clauses import csv_rows
from frame_reader import graphs
from measure import files, save, unpack
from reader import digest, load


def run(work, chain, alias, prior, base, out):
    review = load(work / "review.json")
    assert [(k, h) for k, table in review.items() for h in table] == [
        (r["sample"], r["sha"]) for r in csv_rows(out / "review.csv")
    ]
    items = {i["name"]: i for i in load(work / "blind.json")}
    results = {r["name"]: r for r in csv_rows(out / "mock.csv")}
    rows = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            num = int(batch.column(0)[0].as_py())
            if num > 2:
                continue
            scope = f"{split}-{num:02}"
            doc = batch.to_pylist()[0]
            turns = list(unpack(doc["chat"]))
            (lit, prev, latest, _), extra = graphs(
                scope, chain, alias, prior, work, ("event",)
            )
            paths = extra["event"] | latest | prev | lit
            labels = [
                (cat, q)
                for cat, group in ast.literal_eval(doc["probing_questions"]).items()
                for q in group
            ]
            for name, item in items.items():
                key, i, arm = name.rsplit("-", 2)
                if key != scope:
                    continue
                cat, q = labels[int(i)]
                assert q["question"] == item["question"]
                obs = view(arm, paths, item["positions"], cat, q, turns)
                r = results.pop(name)
                assert (
                    obs["evidence_sha"] == r["evidence_sha"] == digest(item["evidence"])
                )
                rows.append({"name": name, "credit": r["credit"], **obs})
    assert not results and len(rows) == 64
    save(out / "reader-coverage.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
