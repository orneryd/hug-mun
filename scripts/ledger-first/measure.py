"""Only this offline evaluator uses BEAM metadata and source references."""

import ast
import csv
import hashlib
import sys
from pathlib import Path

import pyarrow.parquet as pq
from reader import cases, digest, load, pack

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-m3"))
from audit import diagnostic, documents, files, group_sources, packed, unpack
from evaluate import ids, numeric, targets

__all__ = [
    "diagnostic",
    "files",
    "group_sources",
    "ids",
    "numeric",
    "save",
    "sha",
    "targets",
    "unpack",
]


def save(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def coverage(root, base, hybrid, dest):
    src = base / "sources"
    results = []
    sets = []
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            folder = root / "runs" / key
            meta = load(folder / "sealed.json")
            assert meta["hash"] == sha(root / "parsed" / (key + ".jsonl"))
            sets.append(
                dict(
                    key=key,
                    **meta,
                    input_sha=sha(root / "inputs" / (key + ".json")),
                    reads_sha=sha(folder / "result.json"),
                )
            )
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            tasks = ast.literal_eval(row["probing_questions"])
            labels = [
                (cat, n, q)
                for cat, group in tasks.items()
                for n, q in enumerate(group, 1)
            ]
            blind = load(hybrid / "data" / key / "blind.json")
            qs = load(root / "questions" / (key + ".json"))
            for i, ((cat, n, q), old, item, text) in enumerate(
                zip(labels, blind, load(folder / "result.json"), qs, strict=True)
            ):
                assert old["question"] == text == q["question"]
                if cat not in ("event_ordering", "knowledge_update"):
                    continue
                for method in ["hybrid", "24", "96"]:
                    if method == "hybrid":
                        output = old["evidence"]
                        ids = packed(old, docs)
                        count = len(ids)
                    else:
                        output = pack(item[method])
                        count = output.count("\n")
                        ids = {f"u{x[0]}" for x in item[method][:count]}
                        assert count <= int(method)
                    assert ids <= set(docs) and len(output) <= 16000
                    status, groups, low, high = diagnostic(cat, q, turns, ids)
                    results.append(
                        {
                            "key": key,
                            "index": i,
                            "category": cat,
                            "question": n,
                            "arm": method,
                            "status": status,
                            "groups": groups,
                            "low": low,
                            "high": high,
                            "rows": count,
                            "sources": len(ids),
                            "chars": len(output),
                            "evidence_sha": digest(output),
                        }
                    )
    assert len(sets) == 100 and len(results) == 1200
    prior = {}
    with (dest.parent / "beam-m3" / "coverage.csv").open() as f:
        for row in csv.DictReader(f):
            if row["method"] == "hybrid":
                prior[
                    (
                        row["split"] + "-" + row["conversation"].zfill(2),
                        row["category"],
                        int(row["question"]),
                    )
                ] = row
    for item in results:
        if item["arm"] == "hybrid":
            old = prior.pop((item["key"], item["category"], item["question"]))
            assert [item["low"], item["high"], item["sources"]] == [
                int(old[k]) for k in ("packed_low", "packed_high", "packed")
            ]
    assert not prior
    save(dest / "datasets.csv", sets)
    save(dest / "coverage.csv", results)


def grades(root, base, hybrid, dest):
    rows = []
    for name, cat, arm, q, evidence in cases(root, base, hybrid):
        a = load(root / "reader" / (name + ".json"))
        j = load(root / "judge" / (name + ".json"))
        rows.append(
            {
                "name": name,
                "category": cat,
                "arm": arm,
                "chars": len(evidence),
                "evidence_sha": digest(evidence),
                "reader_id": a["id"],
                "answer_sha": digest(a["text"]),
                "input_tokens": a["usage"]["prompt_tokens"],
                "output_tokens": a["usage"]["completion_tokens"],
                "reader_stop": a["finish"],
                "judge_id": j["id"],
                "judge_stop": j["finish"],
                "credit": j["credit"],
            }
        )
    save(dest / "mock.csv", rows)


if __name__ == "__main__":
    {"coverage": coverage, "mock": grades}[sys.argv[1]](*map(Path, sys.argv[2:]))
