"""Post hoc diagnostic for numbers elsewhere in a retrieved source turn."""

import ast
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from clauses import NOTES, csv_rows, source
from measure import files, ids, numeric, save, unpack


def distance(needed, spans, matched):
    # A question is restored only when every missing value can be reached.
    nearby = defaultdict(list)
    for turn, items in spans.items():
        anchors = [
            i for i, (offset, _) in enumerate(items) if (turn, offset) in matched
        ]
        if not anchors:
            continue
        for i, (_, span) in enumerate(items):
            for value in needed & numeric(span):
                nearby[value].append(min(abs(i - j) for j in anchors))
    if any(v not in nearby for v in needed):
        return None
    return max(min(nearby[v]) for v in needed)


def run(root, base, out):
    meta = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    cases = {
        (r["key"], int(r["index"])): r
        for r in csv_rows(out / "support.csv")
        if r["all_clauses"] == "0"
    }
    results = []
    src = base / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = batch.to_pylist()[0]
            key = f"{split}-{int(row['conversation_id']):02}"
            if not any(k == key for k, _ in cases):
                continue
            msgs, index, reads = source(root, key, meta[key])
            turns = list(unpack(row["chat"]))
            labels = [
                q
                for group in ast.literal_eval(row["probing_questions"]).values()
                for q in group
            ]
            for i, q in enumerate(labels):
                if (key, i) not in cases:
                    continue
                ref = cases.pop((key, i))
                wanted = ids(q["source_chat_ids"]["updated_info"])
                cited = {
                    j
                    for j, t in enumerate(turns, 1)
                    if t["role"] == "user" and str(t["id"]) in wanted
                }
                required = (numeric(q["answer"]) - numeric(q["question"])) & numeric(
                    "\n".join(msgs[j] for j in cited)
                )
                matched = {(t, k) for t, k, *_ in reads[i]["96"] if t in cited}
                spans = defaultdict(list)
                for (t, k), item in sorted(index.items()):
                    if t in cited:
                        spans[t].append((k, msgs[t][k : item["stop"]]))
                radius = distance(required, spans, matched)
                if ref["turns"] == "0":
                    assert radius is None
                assert radius != 0
                results.append(
                    {
                        "key": key,
                        "index": i,
                        "same_turn": int(ref["turns"]),
                        "closest_radius": radius,
                    }
                )
    assert not cases
    save(out / "distance.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
